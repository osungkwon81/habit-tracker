#include "driver_20000.cpp"

namespace focus10 {
constexpr int cases=40000;
constexpr std::array<int,10> spans{40,52,64,76,88,104,128,160,208,272};
constexpr std::array<int,10> middle_sizes{14,16,18,20,24,28,36,44,54,62};
constexpr std::array<int,10> offsets{760,880,960,1016,1040,1072,1136,1240,1440,1720};
using review::Ten;

Pool reproduce(const std::array<const Pool*,10>& pools,const review::Points& points,Mask focus,Mask seed) {
    const Mask salt=seed^0x845956efULL^(2*0xbc01decULL);
    Pool bank;
    std::unordered_set<Mask> seen;
    seen.reserve(36000);
    for (int i:{0,2,9}) for (Mask ticket:*pools[i]) {
        if (seen.insert(ticket).second) bank.push_back(ticket);
    }
    const auto parent=review::ordered(*pools[4],[&](Mask ticket) {
        return fifth::jitter(ticket,salt)+review::weight(1,points.at(ticket),ticket,focus);
    });
    const auto donors=review::ordered(bank,[&](Mask ticket) {
        const auto& e=points.at(ticket);
        return fifth::jitter(ticket,salt^0xa46cb5ULL)+.77*review::weight(1,e,ticket,focus)+.13*review::stable(e);
    });
    return review::combine(parent,donors,11400);
}

std::array<Pool,5> orders(const Pool& raw,const review::Points& points,Mask seed) {
    std::vector<int> triples(45*45*45);
    for (auto ticket:raw) third::triples(ticket,[&](int i){++triples[i];});
    std::array<Pool,5> out;
    for (int method=0;method<5;++method) {
        out[method]=review::ordered(raw,[&](Mask ticket) {
            const auto& e=points.at(ticket);
            const double noise=fifth::jitter(ticket,seed^((method+1)*0xa8a45d3fULL));
            if (method==0) return noise+.45*e.common+.23*e.middle;
            if (method==1) return noise+.44*review::stable(e)+.24*review::forecast(e);
            if (method==2) return noise+.43*e.recent-.18*e.middle+.12*e.long_term;
            if (method==3) {
                double rare=0;
                third::triples(ticket,[&](int i){rare+=1./triples[i];});
                return noise+2.4*rare;
            }
            return noise;
        });
    }
    return out;
}

std::array<std::vector<Pool>,3> groups(const Pool& order,const review::Points& points,Mask focus) {
    std::array<std::vector<Pool>,3> bins;
    bins[0].resize(28);
    bins[1].resize(11);
    bins[2].resize(49);
    for (auto ticket:order) {
        const int sum=compressed::ball_sum(ticket);
        bins[0][count(ticket&focus)*4+std::clamp((sum-72)/34,0,3)].push_back(ticket);
        bins[1][points.at(ticket).common].push_back(ticket);
        bins[2][count(ticket&0x7fffULL)*7+count((ticket>>15)&0x7fffULL)].push_back(ticket);
    }
    return bins;
}

Pool first(const std::array<Pool,5>& ranked,const std::array<std::vector<Pool>,3>& bins,
           int rank,int scope,int width,Mask seed) {
    const Pool& order=ranked[rank];
    const int n=spans[width],offset=offsets[width];
    if (scope==0) return Pool(order.begin()+offset,order.begin()+offset+n);
    if (scope>=4 && scope<=6) return compressed::scatter(bins[scope-4],n,width,seed);
    Pool out;
    out.reserve(n);
    if (scope==1 || scope==3 || scope==7) {
        const int edge=scope==1 ? offset : scope==3 ? 0 : 1100+width*70;
        const int other=scope==1 ? 5700+width*80 : scope==3 ? offset : 9000-width*140;
        const auto& alternative=ranked[(rank+(scope==7?1:2))%5];
        Membership seen;
        int a=edge,b=other;
        for (int j=0;int(out.size())<n;++j) {
            const Mask ticket=j%3!=2 ? order[a++] : alternative[b++];
            if (seen.add(ticket)) out.push_back(ticket);
        }
        return out;
    }
    if (scope==2 || scope==9) {
        const int window=scope==2 ? size : 3000;
        for (int i=0;i<n;++i) {
            const int a=i*window/n,b=(i+1)*window/n;
            out.push_back(order[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    int step=1+int(fifth::mix(seed^0x77d024ULL)%size);
    while (std::gcd(step,size)!=1) ++step;
    const int start=fifth::mix(seed)%size;
    for (int i=0;i<n;++i) out.push_back(order[(start+i*step)%size]);
    return out;
}

Pool middle(const Pool& pool,const review::Frequencies& frequency,const review::Points& points,int width,int policy,Mask seed) {
    const int n=pool.size(),k=middle_sizes[width];
    if (policy==6) return pool;
    if (policy==2 || policy==3 || policy==7) {
        Pool out;
        out.reserve(k);
        if (policy==2) for (int i=0;i<k;++i) out.push_back(pool[i%2==0?i/2:n-1-i/2]);
        else if (policy==3) for (int i=0;i<k;++i) {
            const int a=i*n/k,b=(i+1)*n/k;
            out.push_back(pool[a+fifth::mix(seed^i)%(b-a)]);
        } else {
            const int retained=k/2;
            out.insert(out.end(),pool.begin(),pool.begin()+retained);
            Pool remainder(pool.begin()+retained,pool.end());
            std::mt19937_64 rng(seed);
            std::shuffle(remainder.begin(),remainder.end(),rng);
            out.insert(out.end(),remainder.begin(),remainder.begin()+k-retained);
        }
        return out;
    }
    std::vector<int> ix(n);
    std::vector<double> scores(n);
    std::iota(ix.begin(),ix.end(),0);
    for (int i=0;i<n;++i) {
        const auto ticket=pool[i];
        const auto& e=points.at(ticket);
        const double noise=fifth::jitter(ticket,seed);
        int density=0;
        double rarity=0;
        for (Mask m=ticket;m;m&=m-1) {
            const int observed=frequency[__builtin_ctzll(m)];
            density+=observed;
            rarity+=1./observed;
        }
        switch (policy) {
            case 0:scores[i]=.018*density+.32*noise-.008*i;break;
            case 1:scores[i]=3.8*rarity+.42*noise-.06*i/n;break;
            case 4:scores[i]=noise+.37*review::stable(e)+.22*review::forecast(e);break;
            default:scores[i]=noise+.18*(i%2==0 ? count(ticket&pool.front()) : 6-count(ticket&pool.back()));break;
        }
    }
    broad::trim_with_key(pool,ix,k,scores);
    Pool out;
    out.reserve(k);
    for (int i:ix) out.push_back(pool[i]);
    return out;
}

struct OverlapTable {
    std::vector<std::uint8_t> counts;
    int n;
    explicit OverlapTable(const Pool& pool):counts(pool.size()*pool.size()),n(pool.size()) {
        for (int i=0;i<n;++i) for (int j=0;j<i;++j) {
            counts[i*n+j]=counts[j*n+i]=count(pool[i]&pool[j]);
        }
    }
    int get(int a,int b) const {return counts[a*n+b];}
};

Ten choose(const Pool& pool,const OverlapTable& overlaps,int policy,Mask seed) {
    const int n=pool.size();
    Ten out{};
    if (policy==0 || policy==1 || policy==2 || policy==3 || policy==9) {
        if (policy==0) std::copy_n(pool.begin(),10,out.begin());
        else if (policy==1) {
            Pool copy=pool;
            std::mt19937_64 rng(seed);
            std::shuffle(copy.begin(),copy.end(),rng);
            std::copy_n(copy.begin(),10,out.begin());
        } else if (policy==2) {
            for (int i=0;i<10;++i) {
                const int a=i*n/10,b=(i+1)*n/10;
                out[i]=pool[a+fifth::mix(seed^i)%(b-a)];
            }
        } else if (policy==3) {
            const int shift=fifth::mix(seed)%n;
            for (int i=0;i<10;++i) out[i]=pool[(shift+i*n/10)%n];
        } else {
            for (int i=0;i<5;++i) {
                const int a=i*n/10,b=(i+1)*n/10,c=(9-i)*n/10,d=(10-i)*n/10;
                out[i*2]=pool[a+fifth::mix(seed^i)%(b-a)];
                out[i*2+1]=pool[c+fifth::mix(seed^(i+100))%(d-c)];
            }
        }
        return out;
    }
    std::vector<int> pairs(n),triples(n),maximum(n),total(n),jitter(n);
    std::vector<bool> selected(n);
    Mask covered=0;
    for (int i=0;i<n;++i) jitter[i]=fifth::mix(seed^pool[i])%79;
    for (int t=0;t<10;++t) {
        int best=-1,best_cost=0;
        if (policy==7 && t<4) best=t;
        else for (int i=0;i<n;++i) if (!selected[i]) {
            int cost=jitter[i];
            switch (policy) {
                case 4:cost+=110*maximum[i]+18*total[i]+i*28/n;break;
                case 5:cost+=70*pairs[i]+150*triples[i]+i*30/n;break;
                case 6:cost+=190*triples[i]-16*total[i];break;
                case 7:cost+=65*pairs[i]-24*count(pool[i]&~covered);break;
                default:cost+=(t%2==0?90*maximum[i]+12*total[i]:39*pairs[i]-23*count(pool[i]&~covered));break;
            }
            if (best<0 || cost<best_cost) {best=i;best_cost=cost;}
        }
        selected[best]=true;
        out[t]=pool[best];
        covered|=out[t];
        for (int i=0;i<n;++i) {
            const int k=overlaps.get(best,i);
            maximum[i]=std::max(maximum[i],k);
            total[i]+=k;
            pairs[i]+=k*(k-1)/2;
            triples[i]+=k*(k-1)*(k-2)/6;
        }
    }
    return out;
}
}  // namespace focus10

int main() {
    using namespace focus10;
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
        std::vector<Pool> firsts,middles;
        std::vector<broad::FinalCase> results;
        firsts.reserve(500);
        middles.reserve(4000);
        results.reserve(n);
        std::set<std::array<Mask,2>> unique;
        auto current=ids.begin();
        for (int rank=0;rank<5 && current!=ids.end();++rank) {
            if (*current>=(rank+1)*8000) continue;
            const auto bins=focus10::groups(ranked[rank],points,panels[1].mask);
            for (int scope=0;scope<10 && current!=ids.end();++scope) for (int width=0;width<10 && current!=ids.end();++width) {
                const int group_id=rank*8000+scope*800+width*80;
                if (*current>=group_id+80) continue;
                const Mask group_seed=seed^((rank+1)*0xbccb3d11ULL)^((scope+1)*0x9bbd8ac3ULL)^((width+1)*0x5d204e97ULL);
                firsts.push_back(focus10::first(ranked,bins,rank,scope,width,group_seed));
                const auto frequency=review::counts(firsts.back());
                for (int policy=0;policy<8 && current!=ids.end();++policy) {
                    const int policy_id=group_id+policy*10;
                    if (*current>=policy_id+10) continue;
                    const Mask middle_seed=group_seed^((policy+1)*0x3ea37becULL);
                    middles.push_back(focus10::middle(firsts.back(),frequency,points,width,policy,middle_seed));
                    const OverlapTable overlaps(middles.back());
                    while (current!=ids.end() && *current<policy_id+10) {
                        if (*current<policy_id) return 2;
                        const int method=*current-policy_id;
                        const auto ten=focus10::choose(middles.back(),overlaps,method,middle_seed^((method+1)*0x61b90999ULL));
                        unique.insert(compressed::set_fingerprint(ten));
                        results.push_back({int(firsts.size()-1),int(middles.size()-1),ten});
                        ++current;
                    }
                }
            }
        }
        if (results.size()!=ids.size()) return 2;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        std::cout<<hash(*roots[0])<<' '<<broad::commitment(results,firsts,middles)<<' '<<unique.size()<<'\n';
        std::cout<<hash(raw)<<'\n'<<std::flush;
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
        std::cout<<'\n';
        review::byte_counts(raw,main,bonus);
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
