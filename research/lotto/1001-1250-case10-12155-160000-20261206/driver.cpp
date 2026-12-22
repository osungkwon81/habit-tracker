#include "driver_rounds80000.cpp"

namespace refine {
constexpr int cases=160000;
constexpr std::array<int,10> first_sizes{44,52,64,72,80,88,96,112,128,160};
constexpr std::array<int,10> mid_sizes{16,18,20,22,24,28,32,36,40,48};
using rounds::Ten;
using rounds::ProbeBits;

Pool first(const std::array<Pool,5>& ranks,const std::array<std::vector<Pool>,3>& bins,
           int rank,int scope,int w,Mask seed) {
    const int n=first_sizes[w];
    const auto& order=ranks[rank];
    if (scope>=6 && scope<=8) return compressed::scatter(bins[scope-6],n,w,seed);
    if (scope==4) {
        const int start=850+44*w;
        return Pool(order.begin()+start,order.begin()+start+n);
    }
    Pool out;
    out.reserve(n);
    if (scope==5 || scope==9) {
        const int span=scope==5?size:3600;
        for (int i=0;i<n;++i) {
            const int a=i*span/n,b=(i+1)*span/n;
            out.push_back(order[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    Membership seen;
    constexpr std::array<int,4> first_starts{150,0,750,1450};
    constexpr std::array<int,4> later_starts{7900,5300,6500,9400};
    int a=first_starts[scope],b=later_starts[scope];
    const auto& partner=ranks[(rank+(scope==0?4:scope==1?2:scope==2?3:1))%5];
    for (int i=0;int(out.size())<n;++i) {
        const bool use_first=scope==3 ? i%3==0 : scope==2? i%3!=2 : i%2==0;
        const Mask m=use_first?order[a++]:partner[b++];
        if (seen.add(m)) out.push_back(m);
    }
    return out;
}

Pool middle(const Pool& first,const review::Frequencies& frequency,int w,int method,Mask seed) {
    const int n=first.size(),k=mid_sizes[w];
    if (method==0) return first;
    if (method==1) return Pool(first.begin(),first.begin()+k);
    if (method==2 || method==3) {
        Pool out;
        out.reserve(k);
        const int shift=fifth::mix(seed)%n;
        for (int i=0;i<k;++i) {
            const int a=i*n/k,b=(i+1)*n/k;
            out.push_back(method==2?first[(shift+i*n/k)%n]:first[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    if (method==7) {
        std::vector<Pool> bins(10);
        for (auto m:first) bins[std::clamp((compressed::ball_sum(m)-52)/17,0,9)].push_back(m);
        return compressed::scatter(bins,k,method,seed);
    }
    std::vector<int> indices(n);
    std::vector<double> values(n);
    std::iota(indices.begin(),indices.end(),0);
    for (int i=0;i<n;++i) {
        double frequency_sum=0,rarity=0;
        for (Mask m=first[i];m;m&=m-1) {
            const int f=frequency[__builtin_ctzll(m)];
            frequency_sum+=f;
            rarity+=1./f;
        }
        const double j=fifth::jitter(first[i],seed);
        if (method==4) values[i]=.014*frequency_sum+.44*j-.005*i;
        else if (method==5) values[i]=3.6*rarity+.46*j;
        else values[i]=j+(i%2==0?1.1:-.8)*frequency_sum/n;
    }
    broad::trim_with_key(first,indices,k,values);
    Pool out;
    for (int i:indices) out.push_back(first[i]);
    return out;
}

class Exposure {
    int n;
    std::vector<uint16_t> table;
public:
    explicit Exposure(const Pool& pool,bool needed):n(pool.size()) {
        if (!needed) return;
        table.resize(n*n);
        for (int i=0;i<n;++i) for (int j=0;j<i;++j) {
            const int penalty=rounds::risk[count(pool[i]&pool[j])]/32;
            table[i*n+j]=table[j*n+i]=penalty;
        }
    }
    const uint16_t* row(int i) const {return table.data()+i*n;}
    int at(int i,int j) const {return table[i*n+j];}
};

Ten lightweight(const Pool& pool,int method,Mask seed) {
    if (method<8) return rounds::lightweight(pool,method,seed);
    const int n=pool.size();
    Ten out{};
    for (int i=0;i<5;++i) out[i]=pool[method==8?i:2*i];
    int available=0;
    std::array<int,160> rest{};
    for (int i=0;i<n;++i) if (i>= (method==8?5:10) || (method==9 && i%2==1)) rest[available++]=i;
    for (int i=0;i<5;++i) {
        const int a=i*available/5,b=(i+1)*available/5;
        out[5+i]=pool[rest[a+fifth::mix(seed^i)%(b-a)]];
    }
    return out;
}

Ten greedy(const Pool& pool,const Exposure& exposure,const std::vector<ProbeBits>& potential,int method,Mask seed) {
    const int n=pool.size();
    constexpr int max_middle=160;
    std::array<int,max_middle> total{},maximum{},jitter{};
    std::array<bool,max_middle> selected{};
    for (int i=0;i<n;++i) jitter[i]=fifth::mix(seed^pool[i])%83;
    Ten out{};
    std::array<int,10> positions{};
    ProbeBits covered{};
    Mask numbers=0;
    const bool use_probes=method>=30 && method<36;
    const int flavor=(method-10)/5;
    const int kind=method<30 ? (method-10)%5 : method%3;
    for (int slot=0;slot<10;++slot) {
        int best=-1,value=0;
        if (slot==0 && kind!=4) {
            if (kind==0) best=0;
            if (kind==1) best=n/2;
            if (kind==2) best=n-1;
            if (kind==3) best=fifth::mix(seed)%n;
        }
        if (best<0) for (int i=0;i<n;++i) if (!selected[i]) {
            int cost=0;
            if (use_probes) {
                int new_draws=0;
                for (int w=0;w<3;++w) new_draws+=count(potential[i][w]&~covered[w]);
                cost=total[i]/(method%2==0?2:1)-(80+35*((method-30)/2))*new_draws+jitter[i];
            } else {
                const int objective=method>=36?method-36:flavor;
                if (objective==0) cost=total[i]+jitter[i];
                else if (objective==1) cost=2*maximum[i]+total[i]/2+jitter[i];
                else if (objective==2) cost=(slot%2==0?total[i]:maximum[i]*2)-20*count(pool[i]&~numbers)+jitter[i];
                else cost=total[i]+maximum[i]-17*count(pool[i]&~numbers)+i*100/n+jitter[i];
            }
            if (best<0 || cost<value) {best=i;value=cost;}
        }
        positions[slot]=best;
        selected[best]=true;
        out[slot]=pool[best];
        numbers|=pool[best];
        if (use_probes) for (int w=0;w<3;++w) covered[w]|=potential[best][w];
        const auto* row=exposure.row(best);
        for (int i=0;i<n;++i) {
            total[i]+=row[i];
            maximum[i]=std::max(maximum[i],int(row[i]));
        }
    }
    if (method>=36) {
        int best_delta=0,new_pick=-1,old_slot=-1;
        for (int slot=0;slot<10;++slot) {
            const int old=positions[slot];
            for (int i=0;i<n;++i) if (!selected[i]) {
                const int delta=total[i]-exposure.at(i,old)-total[old];
                if (delta<best_delta) {best_delta=delta;new_pick=i;old_slot=slot;}
            }
        }
        if (new_pick>=0) out[old_slot]=pool[new_pick];
    }
    return out;
}
}  // namespace refine

int main() {
    using namespace refine;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if (rounds::risk.front()!=400 || rounds::risk.back()!=194130) return 2;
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
        const Mask previous_salt=root_seed^(3*0xe0573c9ULL)^0xaff76b33ULL^(5*0xbc981a55ULL);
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
        Ten final3441{};
        std::copy_n(mid3441.begin(),10,final3441.begin());
        const Ten uniform=last::uniform_from_root(raw,seed^0x8036a401de6ULL);
        const rounds::ProbeBank probes(raw,seed^0x62c48738bULL);
        const auto old_bins=focus10::groups(ranked[0],points,panels[1].mask);
        const Mask stop12155=seed^0x571fcd5bULL^(8*0xb879064ULL)^(6*0x5159b11ULL);
        const Pool first12155=rounds::first(ranked,old_bins,0,7,5,stop12155);
        const Pool mid12155=rounds::middle(first12155,review::counts(first12155),5,7,stop12155^(8*0x33b68fccULL));
        const Ten final12155=rounds::choose(mid12155,{},14,(stop12155^(8*0x33b68fccULL))^(15*0x1c55547bULL));


        std::vector<Pool> firsts,mids;
        std::vector<broad::FinalCase> outputs;
        firsts.reserve(500);
        mids.reserve(4000);
        outputs.reserve(n);
        std::unordered_set<Mask> fingerprints;
        fingerprints.reserve(n*2);
        auto current=ids.begin();
        for (int rank=0;rank<5 && current!=ids.end();++rank) {
            if (*current>=(rank+1)*32000) continue;
            const auto bins=focus10::groups(ranked[rank],points,panels[1].mask);
            for (int scope=0;scope<10 && current!=ids.end();++scope) for (int w=0;w<10 && current!=ids.end();++w) {
                const int group=rank*32000+scope*3200+w*320;
                if (*current>=group+320) continue;
                const Mask fs=seed^((rank+1)*0xdbf662aULL)^((scope+1)*0x1d2ba63ULL)^((w+1)*0x6216dbf3ULL);
                firsts.push_back(refine::first(ranked,bins,rank,scope,w,fs));
                const auto frequency=review::counts(firsts.back());
                for (int m=0;m<8 && current!=ids.end();++m) {
                    const int block=group+m*40;
                    if (*current>=block+40) continue;
                    const Mask ms=fs^((m+1)*0x41037baULL);
                    mids.push_back(refine::middle(firsts.back(),frequency,w,m,ms));
                    const auto greedy_id=std::lower_bound(current,ids.end(),block+10);
                    const Exposure exposure(mids.back(),greedy_id!=ids.end() && *greedy_id<block+40);
                    std::vector<ProbeBits> potential;
                    const auto hypothetical=std::lower_bound(current,ids.end(),block+30);
                    if (hypothetical!=ids.end() && *hypothetical<block+36) {
                        for (Mask ticket:mids.back()) potential.push_back(probes.get(ticket));
                    }
                    while (current!=ids.end() && *current<block+40) {
                        if (*current<block) return 2;
                        const int method=*current-block;
                        const Mask ts=ms^((method+1)*0x74fb9263ULL);
                        const auto ten=method<10?refine::lightweight(mids.back(),method,ts):
                            refine::greedy(mids.back(),exposure,potential,method,ts);
                        outputs.push_back({int(firsts.size()-1),int(mids.size()-1),ten});
                        const auto sig=compressed::set_fingerprint(ten);
                        fingerprints.insert(fifth::mix(sig[0])^sig[1]);
                        ++current;
                    }
                }
            }
        }
        if (outputs.size()!=ids.size()) return 2;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        std::cout<<hash(raw)<<' '<<broad::commitment(outputs,firsts,mids)<<' '<<fingerprints.size()<<'\n'<<std::flush;
        int check;
        if (!(std::cin>>check) || check!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || count(bonus)!=1 || bonus>>45 || (main&bonus)) return 2;
        review::byte_counts(raw,main,bonus);
        const auto controls=std::array<const Ten*,4>{&final12155,&uniform,&final3441,&control_final};
        for (const Ten* c:controls) std::cout<<compressed::packed_grade(*c,main,bonus)<<' ';
        std::cout<<'\n';
        for (const Ten* c:controls) {
            for (Mask ticket:*c) std::cout<<ticket<<' ';
            std::cout<<'\n';
        }
        std::vector<int> audited;
        for (int i=0;i<n;++i) {
            const auto& row=outputs[i];
            const int score=compressed::packed_grade(row.games,main,bonus);
            std::cout<<score<<' ';
            const int id=ids[i];
            if (!search || (id%3==rep && (id*37+11+rep*23)%250==draw-1001) || score%1331>0) audited.push_back(i);
        }
        std::cout<<'\n'<<audited.size()<<'\n';
        for (int i:audited) {
            const auto& row=outputs[i];
            for (Mask m:row.games) {
                if (std::find(mids[row.stage2].begin(),mids[row.stage2].end(),m)==mids[row.stage2].end() ||
                    std::find(firsts[row.stage1].begin(),firsts[row.stage1].end(),m)==firsts[row.stage1].end())
                    throw std::runtime_error("final ticket not in earlier stages");
            }
            std::cout<<ids[i]<<' ';
            for (Mask m:row.games) std::cout<<m<<' ';
            std::cout<<'\n';
        }
        std::cout<<std::flush;
    }
    return std::cin.eof()?0:1;
}
