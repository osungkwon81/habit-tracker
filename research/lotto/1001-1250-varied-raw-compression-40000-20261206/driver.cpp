#include "driver_40000.cpp"

namespace varied {
constexpr int cases=40000, raw_count=50, per_raw=800;
constexpr Mask universe=(Mask{1}<<45)-1;
constexpr std::array<int,5> retain{0,2400,6000,9600,11400};
constexpr std::array<int,10> first_sizes{88,76,128,120,88,192,260,64,320,480};
constexpr std::array<int,10> mid_sizes{24,20,32,48,64,32,24,40,80,480};
using review::Ten;

struct WeightedPairs {
    std::array<std::array<int,45>,45> score{};
    explicit WeightedPairs(const Pool& past) {
        for (int i=0;i<312;++i) {
            const auto m=past[i];
            for (Mask a=m;a;a&=a-1) {
                const int x=__builtin_ctzll(a);
                for (Mask b=a&(a-1);b;b&=b-1) {
                    const int y=__builtin_ctzll(b);
                    score[x][y]+=i<52?4:1;
                    score[y][x]+=i<52?4:1;
                }
            }
        }
    }
    Mask ticket(std::mt19937_64& rng,bool positive) const {
        int previous=fourth::index(rng,45);
        Mask m=Mask{1}<<previous;
        for (int j=1;j<6;++j) {
            std::array<int,45> weights{};
            int total=0;
            for (int i=0;i<45;++i) if (!(m&(Mask{1}<<i))) {
                const int strength=score[previous][i];
                weights[i]=positive?6+strength:120/(6+strength)+2;
                total+=weights[i];
            }
            int position=fourth::index(rng,total), selected=-1;
            while (position>=0) position-=weights[++selected];
            m|=Mask{1}<<selected;
            previous=selected;
        }
        return m;
    }
};

Mask cold_focus(const Pool& history) {
    std::array<int,45> scores{},order{};
    for (int i=0;i<156;++i) {
        for (Mask bits=history[i];bits;bits&=bits-1) scores[__builtin_ctzll(bits)]+=i<52?3:1;
    }
    std::iota(order.begin(),order.end(),0);
    std::sort(order.begin(),order.end(),[&](int a,int b){return std::pair(scores[a],a)<std::pair(scores[b],b);});
    Mask mask=0;
    for (int i=0;i<16;++i) mask|=Mask{1}<<order[i];
    return mask;
}

std::array<Pool,raw_count> raw_variants(const Pool& raw10,const Pool& raw759,
        const std::array<const Pool*,10>& roots,const std::vector<third::Panel>& panels,const Pool& past,
        const prequential::HistoryIndex& history,Mask seed) {
    const auto pair=WeightedPairs(past);
    const third::Panel cold(cold_focus(past));
    std::array<Pool,raw_count> result;
    for (int family=0;family<10;++family) {
        const Mask salt=seed^((family+1)*0xd5619035ULL);
        std::mt19937_64 rng(salt);
        Pool sampled;
        std::unordered_set<Mask> distinct;
        distinct.reserve(42000);
        auto retain_unique=[&](Mask ticket){if (distinct.insert(ticket).second) sampled.push_back(ticket);};
        if (family==4 || family==9) {
            const std::array<const Pool*,5> sources{&raw10,&raw759,roots[4],roots[5],roots[9]};
            for (int i=0;i<size && sampled.size()<30000;++i) {
                for (const auto* source:sources) retain_unique((*source)[i]);
            }
        }
        int attempts=0;
        while (sampled.size()<18000) {
            if (++attempts>900000) throw std::runtime_error("cannot generate varied raw bank");
            const int i=sampled.size();
            Mask ticket;
            switch (family) {
                case 0:ticket=fourth::uniform(rng);break;
                case 1:ticket=pair.ticket(rng,true);break;
                case 2:ticket=fourth::mutate(past[fourth::index(rng,i%3?156:52)],1+i%4,rng);break;
                case 3:ticket=cold.sample(i%3==0?2:4,rng);break;
                case 5:ticket=panels[2].sample(i%4==0?6:i%4==1?4:5,rng);break;
                case 6:ticket=pair.ticket(rng,false);break;
                case 7:{
                    ticket=fourth::uniform(rng);
                    const int sum=compressed::ball_sum(ticket);
                    const int odd=count(ticket&0x155555555555ULL);
                    const int phase=i%4;
                    if (phase==0 && (sum>112 || odd<2) || phase==1 && (sum<158 || odd>4) ||
                        phase==2 && (sum<113 || sum>157 || odd!=3) || phase==3 && (count(ticket&0x7fffULL)<2 || count(ticket>>30)<2))
                        continue;
                    break;
                }
                case 8:{
                    const Mask left=past[fourth::index(rng,52)],right=past[52+fourth::index(rng,260)];
                    ticket=i%3==0 ? fifth::crossover(left,right,rng) : panels[i%2].sample(i%2?2:4,rng);
                    break;
                }
                default:ticket=fourth::uniform(rng);
            }
            retain_unique(ticket);
        }
        const auto sorted=review::ordered(sampled,[&](Mask ticket) {
            const double noise=fifth::jitter(ticket,salt^0x1984fecULL);
            if (family==0 || family==1 || family==3 || family==6 || family==7) return noise;
            const auto h=history.hits(ticket);
            const double r=h[0],m=h[1]/2.,l=h[2]/3.;
            if (family==4) return noise+1.08*std::min({r,m,l})+.22*(r+m+l);
            if (family==9) return noise+.39*(r+m+l)-.56*std::abs(r-m)-.44*std::abs(m-l);
            if (family==2 || family==8) return noise+.43*r-.12*m+.11*l;
            return noise+.25*(r+m+l);
        });
        const auto& source=(family==0 || family==6 || family==9)?raw759:raw10;
        const Pool parent=review::ordered(source,[&](Mask ticket){return fifth::jitter(ticket,salt^0xe840932ULL);});
        for (int k=0;k<5;++k) result[family*5+k]=review::combine(parent,sorted,retain[k]);
    }
    return result;
}

struct Ranking {
    Pool score,random;
    Ranking(const Pool& raw,const prequential::HistoryIndex& history,const std::vector<Membership>& references,
            bool evidence,Mask seed):random(raw) {
        std::mt19937_64 rng(seed^0xf0e865ULL);
        std::shuffle(random.begin(),random.end(),rng);
        if (evidence) score=review::ordered(raw,[&](Mask m) {
            double common=0;
            for (const auto& r:references) common+=r.contains(m);
            const auto h=history.hits(m);
            return fifth::jitter(m,seed)+.34*common+.42*h[0]+.11*h[1]+.045*h[2];
        });
    }
};

Pool first(const Ranking& ranks,Mask focus,int policy,Mask seed) {
    const int n=first_sizes[policy];
    const auto& ordered=ranks.score;
    if (policy==0) return Pool(ordered.begin()+1040,ordered.begin()+1040+n);
    if (policy==3) return Pool(ordered.begin(),ordered.begin()+n);
    if (policy==4 || policy==9) return Pool(ranks.random.begin(),ranks.random.begin()+n);
    if (policy==1 || policy==8) {
        std::vector<Pool> bins(policy==1?28:49);
        for (auto m:ordered) {
            const int index=policy==1?count(m&focus)*4+std::clamp((compressed::ball_sum(m)-72)/34,0,3):
                count(m&0x7fffULL)*7+count((m>>15)&0x7fffULL);
            bins[index].push_back(m);
        }
        return compressed::scatter(bins,n,policy,seed);
    }
    Pool out;
    out.reserve(n);
    if (policy==2 || policy==5) {
        const int limit=policy==2?size:5000;
        for (int i=0;i<n;++i) {
            const int a=i*limit/n,b=(i+1)*limit/n;
            out.push_back(ordered[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    Membership seen;
    int a=policy==6?200:1040,b=policy==6?6000:8400;
    for (int i=0;int(out.size())<n;++i) {
        const Mask m=i%2==0?ordered[a++]:ranks.random[b++];
        if (seen.add(m)) out.push_back(m);
    }
    return out;
}

Pool middle(const Pool& first,const review::Frequencies& frequency,int policy,Mask seed) {
    const int n=first.size(),k=std::min(n,mid_sizes[policy]);
    if (n==k) return first;
    if (policy==4) return Pool(first.begin(),first.begin()+k);
    if (policy==2 || policy==5 || policy==7) {
        Pool out;
        out.reserve(k);
        if (policy==2) for (int i=0;i<k;++i) out.push_back(first[i%2==0?i/2:n-1-i/2]);
        if (policy==5) for (int i=0;i<k;++i) {
            const int a=i*n/k,b=(i+1)*n/k;
            out.push_back(first[a+fifth::mix(seed^i)%(b-a)]);
        }
        if (policy==7) {
            Pool copied=first;
            std::mt19937_64 rng(seed);
            std::shuffle(copied.begin(),copied.end(),rng);
            out.insert(out.end(),copied.begin(),copied.begin()+k);
        }
        return out;
    }
    if (policy==8) {
        std::vector<Pool> bins(10);
        for (auto m:first) bins[std::clamp((compressed::ball_sum(m)-60)/16,0,9)].push_back(m);
        return compressed::scatter(bins,k,policy,seed);
    }
    std::vector<int> positions(n);
    std::iota(positions.begin(),positions.end(),0);
    std::vector<double> scores(n);
    for (int i=0;i<n;++i) {
        int density=0;
        double rarity=0;
        for (Mask m=first[i];m;m&=m-1) {
            const int f=frequency[__builtin_ctzll(m)];
            density+=f;
            rarity+=1./f;
        }
        const double noise=fifth::jitter(first[i],seed);
        if (policy==0 || policy==1) scores[i]=.018*density+.32*noise-.008*i;
        else if (policy==3) scores[i]=3.5*rarity+.44*noise-.06*i/n;
        else scores[i]=noise+(i%2==0?.8:-.8)*density/n;
    }
    broad::trim_with_key(first,positions,k,scores);
    Pool out;
    for (int i:positions) out.push_back(first[i]);
    return out;
}

Ten choose(const Pool& pool,const focus10::OverlapTable& overlaps,int policy,Mask seed) {
    if (policy==0 || policy==1 || policy==2 || policy==3) return focus10::choose(pool,overlaps,policy,seed);
    if (policy==4) return focus10::choose(pool,overlaps,5,seed);
    if (policy==5) return focus10::choose(pool,overlaps,7,seed);
    if (policy==6) return focus10::choose(pool,overlaps,9,seed);
    Ten out{};
    const int n=pool.size();
    for (int i=0;i<5;++i) {
        out[i]=pool[i];
        const int a=5+i*(n-5)/5,b=5+(i+1)*(n-5)/5;
        out[5+i]=pool[a+fifth::mix(seed^i)%(b-a)];
    }
    return out;
}
}  // namespace varied

int main() {
    using namespace varied;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n;
    if (!(std::cin>>n) || n<0 || n>cases) return 2;
    const bool search=n==0;
    if (search) n=cases;
    std::vector<int> ids(n);
    if (search) std::iota(ids.begin(),ids.end(),0);
    else for (int& id:ids) if (!(std::cin>>id) || id<0 || id>=cases) return 2;
    if (!std::is_sorted(ids.begin(),ids.end()) || std::adjacent_find(ids.begin(),ids.end())!=ids.end()) return 2;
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
        const auto case759=compressed::reproduce(root230,bank4,2,10800,2);
        const auto case988=compressed::reproduce(root230,bank1,4,11880,3);
        const auto case1218=compressed::reproduce(root880,bank4,2,7800,1);
        const std::array<const Pool*,10> roots{&case759.raw,&case405,&case230,&case988.raw,&case1218.raw,
                                               &app,&case749,&case248,&case242,&case880};
        std::vector<Membership> consensus(roots.size());
        for (std::size_t i=0;i<roots.size();++i) for (auto m:*roots[i]) consensus[i].add(m);

        const Mask root_seed=seed^0x91ac1de2ULL;
        const compressed::PoolOrdering previous_759(*roots[0],history,consensus,recent,root_seed);
        const auto groups759=broad::shapes(previous_759.ranked[2],panels[1].mask,consensus);
        const Mask previous_salt=root_seed^(3*0xe0573c9ULL)^0xaff76b33ULL^(5*0xbc981a55ULL);
        const Pool previous_first=broad::initial(previous_759,groups759,2,0,4,previous_salt);
        const Pool previous_mid=broad::middle(previous_first,4,4,previous_salt^(5*0x41e79c33ULL));
        const Ten previous_final=broad::select(previous_mid,broad::overlaps(previous_mid),8,4,previous_salt);
        const Ten base_uniform=last::uniform_all(seed^0x73ab0a1377ULL);


        const Pool no_donors;
        const auto points=review::evidence(roots,consensus,history,no_donors,no_donors);
        const Pool raw=focus10::reproduce(roots,points,panels[1].mask,seed);
        const compressed::PoolOrdering previous_10(raw,history,consensus,recent,root_seed);
        const auto groups10=broad::shapes(previous_10.ranked[2],panels[1].mask,consensus);
        const Pool control_first=broad::initial(previous_10,groups10,2,0,4,previous_salt);
        const Pool control_mid=broad::middle(control_first,4,4,previous_salt^(5*0x41e79c33ULL));
        const Ten control_final=broad::select(control_mid,broad::overlaps(control_mid),8,4,previous_salt);
        const auto ranked=focus10::orders(raw,points,seed^0x5911d7bb3ULL);
        const auto bins3441=focus10::groups(ranked[0],points,panels[1].mask);
        const Mask salt3441=seed^0xbccb3d11ULL^(5*0x9bbd8ac3ULL)^(4*0x5d204e97ULL);
        const Pool first3441=focus10::first(ranked,bins3441,0,4,3,salt3441);
        const Pool mid3441=focus10::middle(first3441,review::counts(first3441),points,3,0,salt3441^0x3ea37becULL);
        const Ten final3441=focus10::choose(mid3441,focus10::OverlapTable(mid3441),0,(salt3441^0x3ea37becULL)^0x61b90999ULL);
        const auto raws=varied::raw_variants(raw,*roots[0],roots,panels,past,history,seed);

        std::vector<Pool> firsts,middles;
        std::vector<broad::FinalCase> results;
        firsts.reserve(500);
        middles.reserve(5000);
        results.reserve(n);
        std::set<std::array<Mask,2>> unique;
        auto current=ids.begin();
        for (int raw_id=0;raw_id<raw_count && current!=ids.end();++raw_id) {
            if (*current>=(raw_id+1)*per_raw) continue;
            const Mask raw_seed=seed^((raw_id+1)*0x1b0fcc49dULL);
            bool needs_rank=false;
            for (auto it=current;it!=ids.end() && *it<(raw_id+1)*per_raw;++it) {
                const int mode=(*it%per_raw)/80;
                if (mode!=4 && mode!=9) {needs_rank=true;break;}
            }
            const Ranking ranking(raws[raw_id],history,consensus,needs_rank,raw_seed);
            for (int a=0;a<10 && current!=ids.end();++a) {
                const int group=raw_id*per_raw+a*80;
                if (*current>=group+80) continue;
                const Mask fs=raw_seed^((a+1)*0xbc5f6f2ULL);
                firsts.push_back(varied::first(ranking,panels[1].mask,a,fs));
                const auto freq=review::counts(firsts.back());
                for (int b=0;b<10 && current!=ids.end();++b) {
                    const int base=group+b*8;
                    if (*current>=base+8) continue;
                    const Mask ms=fs^((b+1)*0x5f257e7ULL);
                    middles.push_back(varied::middle(firsts.back(),freq,b,ms));
                    const focus10::OverlapTable overlaps(middles.back());
                    while (current!=ids.end() && *current<base+8) {
                        if (*current<base) return 2;
                        const int c=*current-base;
                        const auto ten=varied::choose(middles.back(),overlaps,c,ms^((c+1)*0x63c91c7ULL));
                        results.push_back({int(firsts.size()-1),int(middles.size()-1),ten});
                        unique.insert(compressed::set_fingerprint(ten));
                        ++current;
                    }
                }
            }
        }
        if (results.size()!=ids.size()) return 2;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        std::cout<<hash(*roots[0])<<' '<<broad::commitment(results,firsts,middles)<<' '<<unique.size()<<'\n';
        std::cout<<hash(raw)<<' ';
        for (const auto& pool:raws) std::cout<<hash(pool)<<' ';
        std::cout<<'\n'<<std::flush;
        int target;
        if (!(std::cin>>target) || target!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || count(bonus)!=1 || bonus>>45 || (main&bonus)) return 2;
        review::byte_counts(*roots[0],main,bonus);
        review::byte_counts(previous_first,main,bonus);
        review::byte_counts(previous_mid,main,bonus);
        std::cout<<compressed::packed_grade(previous_final,main,bonus)<<' '<<compressed::packed_grade(base_uniform,main,bonus)<<' '
                 <<compressed::packed_grade(control_final,main,bonus)<<' ';
        review::byte_counts(control_first,main,bonus);
        review::byte_counts(control_mid,main,bonus);
        review::byte_counts(raw,main,bonus);
        std::cout<<compressed::packed_grade(final3441,main,bonus)<<'\n';
        for (const auto& pool:raws) review::byte_counts(pool,main,bonus);
        std::cout<<'\n';
        for (const auto& pool:firsts) review::byte_counts(pool,main,bonus);
        std::cout<<'\n';
        for (const auto& pool:middles) review::byte_counts(pool,main,bonus);
        std::cout<<'\n';
        std::vector<int> audited;
        for (int i=0;i<n;++i) {
            const auto& r=results[i];
            const int score=compressed::packed_grade(r.games,main,bonus);
            std::cout<<r.stage1<<' '<<r.stage2<<' '<<score<<' ';
            const int id=ids[i];
            if (!search || (id%3==rep && (id*37+11+rep*23)%250==draw-1001) || score%1331>0) audited.push_back(i);
        }
        std::cout<<'\n'<<audited.size()<<'\n';
        for (int i:audited) {
            const auto& row=results[i];
            for (Mask game:row.games) {
                if (std::find(middles[row.stage2].begin(),middles[row.stage2].end(),game)==middles[row.stage2].end() ||
                    std::find(firsts[row.stage1].begin(),firsts[row.stage1].end(),game)==firsts[row.stage1].end())
                    throw std::runtime_error("final is not a subset");
            }
            std::cout<<ids[i]<<' ';
            for (Mask game:row.games) std::cout<<game<<' ';
            std::cout<<'\n';
        }
        std::cout<<std::flush;
    }
    return std::cin.eof()?0:1;
}
