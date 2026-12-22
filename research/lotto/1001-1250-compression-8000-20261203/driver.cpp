#include "raw_final_driver.cpp"

namespace compressed {
constexpr std::array<int,8> shortlist_sizes{40,48,56,64,72,80,88,96};
constexpr std::array<int,8> shortlist_offsets{0,24,64,128,260,520,1040,2080};
constexpr int methods=8000;
constexpr int group_methods=1000;
using Ten=std::array<Mask,10>;

final20::CandidatePool reproduce(const std::vector<final20::Game>& root,const std::vector<final20::Game>& bank,
                                 int retention,int count_kept,int policy) {
    std::vector<const final20::Game*> held,donors;
    for (const auto& x:root) held.push_back(&x);
    for (const auto& x:bank) donors.push_back(&x);
    std::stable_sort(held.begin(),held.end(),[&](auto a,auto b){
        return a->retention[retention]==b->retention[retention] ? a->m<b->m : a->retention[retention]>b->retention[retention];
    });
    std::stable_sort(donors.begin(),donors.end(),[&](auto a,auto b){
        return a->donor_order[policy]==b->donor_order[policy] ? a->m<b->m : a->donor_order[policy]>b->donor_order[policy];
    });
    final20::Shortlist choices(policy);
    Membership kept;
    Pool raw;
    raw.reserve(size);
    for (int i=0;i<count_kept;++i) {
        kept.add(held[i]->m);
        raw.push_back(held[i]->m);
        choices.consider(held[i]);
    }
    for (auto g:donors) {
        if (!kept.contains(g->m)) {
            raw.push_back(g->m);
            choices.consider(g);
        }
        if (raw.size()==size) return {std::move(raw),choices.final(policy)};
    }
    throw std::runtime_error("previous campaign pool did not rebuild");
}

int ball_sum(Mask mask) {
    int total=0;
    while (mask) {total+=__builtin_ctzll(mask)+1;mask&=mask-1;}
    return total;
}

struct PoolOrdering {
    std::array<Pool,5> ranked;
    PoolOrdering(const Pool& pool,const prequential::HistoryIndex& history,const std::vector<Membership>& other,
                 const Pool& recent,Mask seed) {
        std::vector<int> triple_count(45*45*45);
        for (auto m:pool) third::triples(m,[&](int t){++triple_count[t];});
        std::vector<std::array<double,5>> scores;
        scores.reserve(size);
        for (Mask m:pool) {
            const auto h=history.hits(m);
            double rarity=0;
            third::triples(m,[&](int t){rarity+=1./triple_count[t];});
            int consensus=0,close=0;
            for (const auto& bank:other) consensus+=bank.contains(m);
            for (Mask past:recent) close+=count(past&m)>=4;
            auto j=[&](Mask x){return fifth::jitter(m,seed^x);};
            scores.push_back({j(0x50f216ULL),j(0x651b3aULL)+.56*h[0]+.22*h[1]/2.+.22*h[2]/3.,
                j(0xb95307ULL)+.45*consensus+.23*h[1]/2.,j(0x93fe9401ULL)+2.4*rarity,
                j(0xe7a532ULL)+.76*close+.24*h[0]});
        }
        std::vector<int> positions(size);
        for (int rank=0;rank<5;++rank) {
            std::iota(positions.begin(),positions.end(),0);
            std::stable_sort(positions.begin(),positions.end(),[&](int a,int b){
                return scores[a][rank]>scores[b][rank];
            });
            ranked[rank].reserve(size);
            for (int i:positions) ranked[rank].push_back(pool[i]);
        }
    }
};

Pool scatter(const std::vector<Pool>& bins,int n,int width_config,Mask seed) {
    std::vector<int> offsets(bins.size()),strides(bins.size());
    for (std::size_t i=0;i<bins.size();++i) {
        const int length=bins[i].size();
        if (!length) continue;
        const Mask rnd=fifth::mix(seed^((i+1)*0xc556bd39ULL));
        offsets[i]=(rnd>>13)%length;
        int stride=1+2*width_config+3*i;
        while (std::gcd(stride,length)!=1) ++stride;
        strides[i]=stride;
    }
    Pool result;
    result.reserve(n);
    for (int pass=0;static_cast<int>(result.size())<n;++pass) {
        for (std::size_t slot=0;slot<bins.size() && static_cast<int>(result.size())<n;++slot) {
            const auto group=(slot+width_config)%bins.size();
            const int length=bins[group].size();
            if (pass>=length) continue;
            auto index=(offsets[group]+pass*strides[group])%length;
            result.push_back(bins[group][index]);
        }
    }
    return result;
}

std::array<std::vector<Pool>,3> binning(const Pool& ranking,Mask focus) {
    std::array<std::vector<Pool>,3> groups;
    groups[0].resize(10);
    groups[1].resize(6);
    groups[2].resize(7);
    for (int i=0;i<size;++i) {
        const auto m=ranking[i];
        groups[0][i*10/size].push_back(m);
        groups[1][std::min(5,ball_sum(m)/45)].push_back(m);
        groups[2][count(m&focus)].push_back(m);
    }
    return groups;
}

Pool shortlist(const Pool& ranking,const std::array<std::vector<Pool>,3>& groups,
               int scope,int config,Mask seed) {
    const int n=shortlist_sizes[config];
    if (scope==0) return Pool(ranking.begin()+shortlist_offsets[config],ranking.begin()+shortlist_offsets[config]+n);
    if (scope<4) return scatter(groups[scope-1],n,config,seed);
    // Spread offsets across the full order, with a coprime step so positions do not repeat.
    const Mask jitter=fifth::mix(seed^0xa287c231ULL);
    int step=1+static_cast<int>(jitter%size);
    while (std::gcd(step,size)!=1) ++step;
    int offset=(jitter>>17)%size;
    Pool result;
    result.reserve(n);
    for (int j=0;j<n;++j) result.push_back(ranking[(offset+j*step)%size]);
    return result;
}

std::array<Ten,5> select(const Pool& short_pool) {
    std::array<Ten,5> result{};
    std::copy_n(short_pool.begin(),10,result[0].begin());
    constexpr int max_short=96;
    const int n=short_pool.size();
    std::array<std::array<uint8_t,max_short>,max_short> overlap{};
    for (int i=0;i<n;++i) for (int j=0;j<i;++j) overlap[i][j]=overlap[j][i]=count(short_pool[i]&short_pool[j]);
    for (int policy=1;policy<5;++policy) {
        std::array<int,max_short> maximum{},sum{},pairs{},triples{},individual{};
        std::array<bool,max_short> chosen{};
        Mask used=0;
        for (int slot=0;slot<10;++slot) {
            auto key=[&](int i) -> std::array<int,4> {
                switch (policy) {
                    case 1: return {maximum[i],sum[i],i,0};
                    case 2: return {pairs[i],maximum[i],sum[i],i};
                    case 3: return {triples[i],sum[i],maximum[i],i};
                    default: return {individual[i],sum[i],maximum[i],i};
                }
            };
            int selected=-1;
            for (int j=0;j<n;++j) if (!chosen[j] && (selected<0 || key(j)<key(selected))) selected=j;
            chosen[selected]=true;
            const Mask m=short_pool[selected];
            result[policy][slot]=m;
            used|=m;
            for (int j=0;j<n;++j) {
                const int k=overlap[selected][j];
                maximum[j]=std::max(k,maximum[j]);
                sum[j]+=k;
                pairs[j]+=k*(k-1)/2;
                triples[j]+=k*(k-1)*(k-2)/6;
                if (policy==4) individual[j]=count(short_pool[j]&used);
            }
        }
    }
    return result;
}

struct Case {int shortlist_index;Ten games;};

int packed_grade(const Ten& games,Mask main,Mask bonus) {
    std::array<int,5> count_by_rank{};
    for (auto m:games) {
        const int n=count(main&m);
        if (n>=3) ++count_by_rank[n==6?0:n==5?(m&bonus?1:2):n==4?3:4];
    }
    int packed=0;
    for (int rank=4;rank>=0;--rank) packed=packed*11+count_by_rank[rank];
    return packed;
}

std::array<Mask,2> set_fingerprint(const Ten& games) {
    std::array<Mask,2> result{};
    for (Mask m:games) {
        result[0]^=fifth::mix(m^0xfca123bcc1ULL);
        result[1]+=fifth::mix(m^0xe25a21bdULL);
    }
    return result;
}

std::string digest_selection(const std::vector<Case>& choices,const std::vector<Pool>& shorts) {
    std::vector<Mask> fields;
    fields.reserve(10*choices.size()+80*shorts.size());
    for (const auto& short_pool:shorts) {
        fields.push_back(short_pool.size());
        fields.insert(fields.end(),short_pool.begin(),short_pool.end());
    }
    for (const auto& choice:choices) fields.insert(fields.end(),choice.games.begin(),choice.games.end());
    return hash(fields);
}
}  // namespace compressed

int main() {
    using namespace compressed;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw,rep;
    Mask seed;
    while (std::cin>>draw>>rep>>seed) {
        std::vector<third::Panel> panels;
        for (int width:{15,12,18,21,24,15,15}) {
            Mask m;
            if (!(std::cin>>m) || m>>45 || count(m)!=width) return 2;
            panels.emplace_back(m);
        }
        Pool past(312);
        for (auto& m:past) m=read_mask();
        const Pool recent(past.rend()-52,past.rend());
        namespace ref=finalsource::detail;
        const ref::Panel focus(panels[0].mask);
        ref::Rng random(seed^0x734aae29ULL^0x5e777fb9c330f1b7ULL);
        const Pool original=ref::unique_by_slot([&](int slot){return ref::ticket(focus,slot%2==0?2:5,random);});
        const Pool app=yesterday(panels[0].mask,seed^0x1d5ce8b77ULL,original);
        const Pool case52=fourth::rebuild52(app,panels,seed);
        const Pool case242=fifth::ref242(case52,app,seed);
        const Pool case51=third::case51(app,panels[6].mask,recent,seed).pool;
        std::array<Membership,4> earlier{};
        const std::array<const Pool*,4> early{&app,&case52,&case242,&case51};
        for (int i=0;i<4;++i) for (Mask m:*early[i]) earlier[i].add(m);
        fifth::Pairs pairs{};
        for (Mask m:recent) fifth::each_pair(m,[&](int i){++pairs[i];});
        const Pool case248=merged::rebuild248(case242,case52,case51,panels[1],earlier,pairs,seed);
        const std::array<const Pool*,6> reserves{&app,&case52,&case242,&case51,&case248,&original};
        const Pool case405=prequential::rebuild_merge(case248,case52,reserves,panels[1],panels[0],seed,2,80,90,5,2);
        const Pool case749=prequential::rebuild_merge(case242,app,reserves,panels[1],panels[0],seed,3,98,50,45,4);
        const std::array<const Pool*,6> verification{&app,&case242,&case248,&case405,&case749,&case52};
        std::array<Membership,6> refs{};
        for (int i=0;i<6;++i) for (Mask m:*verification[i]) refs[i].add(m);
        const prequential::HistoryIndex history(past);
        const std::array<const Pool*,7> previous{&case405,&case749,&app,&case242,&case248,&case51,&original};
        const auto previous_banks=prequential::raw_banks(past,previous,seed^0x89623c87ULL);
        const Pool shared=prequential::donor_orders(prequential::evidence(previous_banks[4],history,refs),
            seed^(5*0x239e17b31ULL))[1];
        const Pool case230=final20::rebuild_case(case405,history,refs,shared,seed^0x5d1e35dbULL,4);
        const Pool case880=final20::rebuild_case(app,history,refs,shared,seed^(4*0x5d1e35dbULL),2);
        const final20::Roots previous_run_roots{&case405,&case230,&case880,&app};
        const std::array<const Pool*,8> donor_refs{&case405,&case230,&case880,&app,&case242,&case248,&case51,&original};
        const auto banks=final20::make_banks(previous_run_roots,recent,donor_refs,panels[1],panels[0],seed^0x23af0936ULL);
        const Mask score_seed=seed^0x9971cdd221ULL;
        const auto root230=final20::score(case230,history,refs,panels[1].mask,score_seed);
        const auto root880=final20::score(case880,history,refs,panels[1].mask,score_seed);
        const auto bank4=final20::score(banks[4],history,refs,panels[1].mask,score_seed);
        const auto bank1=final20::score(banks[1],history,refs,panels[1].mask,score_seed);
        const auto case759=reproduce(root230,bank4,2,10800,2);
        const auto case988=reproduce(root230,bank1,4,11880,3);
        const auto case1218=reproduce(root880,bank4,2,7800,1);
        const std::array<const Pool*,8> roots{&case759.raw,&case405,&case230,&case988.raw,
                                             &case1218.raw,&app,&case749,&case248};
        std::vector<Membership> consensus(roots.size());
        for (std::size_t i=0;i<roots.size();++i) for (auto m:*roots[i]) consensus[i].add(m);
        std::vector<Pool> shorts;
        std::vector<compressed::Case> choices;
        std::set<std::array<Mask,2>> unique;
        shorts.reserve(1600);
        choices.reserve(methods);
        for (int source=0;source<8;++source) {
            const Mask panel_seed=seed^((source+1)*0x91ac1de2ULL);
            const PoolOrdering ordering(*roots[source],history,consensus,recent,panel_seed);
            for (int rank=0;rank<5;++rank) {
                const auto& ordered=ordering.ranked[rank];
                const auto groups=binning(ordered,panels[1].mask);
                for (int scope=0;scope<5;++scope) for (int config=0;config<8;++config) {
                    const Mask salt=panel_seed^((rank+1)*0x355bbc2ULL)^((scope+1)*0xbb295633ULL)^((config+1)*0x3494bb11ULL);
                    shorts.push_back(shortlist(ordered,groups,scope,config,salt));
                    for (const auto& games:select(shorts.back())) {
                        choices.push_back({static_cast<int>(shorts.size()-1),games});
                        unique.insert(set_fingerprint(games));
                    }
                }
            }
        }
        if (choices.size()!=methods) throw std::runtime_error("incorrect compression case count");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:roots) std::cout<<hash(*p)<<'\n';
        std::cout<<digest_selection(choices,shorts)<<' '<<unique.size()<<'\n';
        std::cout.flush();
        int official;
        if (!(std::cin>>official) || official!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:roots) emit(grade(*p,main,bonus));
        for (auto p:{&case759.selected,&case988.selected,&case1218.selected}) emit(grade(*p,main,bonus));
        std::vector<int> witnesses;
        for (int i=0;i<methods;++i) {
            const auto& c=choices[i];
            const auto& short_pool=shorts[c.shortlist_index];
            const int result=packed_grade(c.games,main,bonus);
            const bool target_in_short=consensus[i/group_methods].contains(main) &&
                std::find(short_pool.begin(),short_pool.end(),main)!=short_pool.end();
            std::cout<<result*2+int(target_in_short)<<' ';
            if ((i%3==rep && (37*i+17+rep*23)%250==draw-1001) || result%1331>0)
                witnesses.push_back(i);
            if ((i+1)%group_methods==0) std::cout<<'\n';
        }
        std::cout<<witnesses.size()<<'\n';
        for (int i:witnesses) {
            const auto& c=choices[i];
            const auto& short_pool=shorts[c.shortlist_index];
            std::cout<<i<<' '<<short_pool.size()<<' ';
            for (auto m:short_pool) std::cout<<m<<' ';
            for (auto m:c.games) std::cout<<m<<' ';
            std::cout<<'\n';
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
