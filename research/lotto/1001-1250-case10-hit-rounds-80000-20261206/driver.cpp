#include "driver_fixed40000.cpp"

namespace rounds {
constexpr int cases=80000;
constexpr std::array<int,10> first_sizes{36,44,54,66,76,88,104,128,160,192};
constexpr std::array<int,10> mid_sizes{14,16,18,20,22,24,28,32,40,48};
using review::Ten;
using ProbeBits=std::array<Mask,3>;

int choose_n(int n,int k) {
    if (k<0 || k>n) return 0;
    int result=1;
    for (int i=1;i<=k;++i) result=result*(n-i+1)/i;
    return result;
}

std::array<int,7> pair_exposure() {
    std::array<int,7> risk{};
    for (int common=0;common<=6;++common) {
        const int unique=6-common;
        for (int c=0;c<=common;++c) for (int a=0;a<=unique;++a) for (int b=0;b<=unique;++b) {
            if (c+a>=3 && c+b>=3) {
                risk[common]+=choose_n(common,c)*choose_n(unique,a)*choose_n(unique,b)*choose_n(33+common,6-c-a-b);
            }
        }
    }
    return risk;
}

const auto risk=pair_exposure();

class ProbeBank {
    std::unordered_map<Mask,ProbeBits> coverage;
public:
    ProbeBank(const Pool& raw,Mask seed) {
        std::mt19937_64 rng(seed);
        std::array<Mask,192> simulated{};
        for (auto& m:simulated) m=fourth::uniform(rng);
        coverage.reserve(raw.size());
        for (Mask game:raw) {
            ProbeBits result{};
            for (int i=0;i<192;++i) if (count(simulated[i]&game)>=3) result[i/64]|=Mask{1}<<(i%64);
            coverage.emplace(game,result);
        }
    }

    const ProbeBits& get(Mask game) const {return coverage.at(game);}
};

Pool first(const std::array<Pool,5>& ranks,const std::array<std::vector<Pool>,3>& bins,int rank,int scope,int w,Mask seed) {
    const auto& order=ranks[rank];
    const int n=first_sizes[w];
    if (scope==0) return Pool(order.begin(),order.begin()+n);
    if (scope==1) return Pool(order.begin()+1040,order.begin()+1040+n);
    if (scope>=4 && scope<=6) return compressed::scatter(bins[scope-4],n,w,seed);
    Pool out;
    out.reserve(n);
    if (scope==2 || scope==9) {
        for (int i=0;i<n;++i) {
            const int limit=scope==2?size:2400;
            const int a=i*limit/n,b=(i+1)*limit/n;
            out.push_back(order[a+fifth::mix(seed^i)%(b-a)]);
        }
    } else if (scope==3 || scope==7) {
        Membership seen;
        int a=scope==3 ? 1040 : 150,b=scope==3 ? 4100 : 7900;
        const auto& second=ranks[(rank+(scope==3?2:4))%5];
        for (int i=0;int(out.size())<n;++i) {
            const Mask m=i%2==0?order[a++]:second[b++];
            if (seen.add(m)) out.push_back(m);
        }
    } else {
        const int offset=fifth::mix(seed)%size;
        int step=1+fifth::mix(seed^0xccab402ULL)%size;
        while (std::gcd(step,size)!=1) ++step;
        for (int i=0;i<n;++i) out.push_back(order[(offset+i*step)%size]);
    }
    return out;
}

Pool middle(const Pool& pool,const review::Frequencies& frequency,int w,int mode,Mask seed) {
    const int n=pool.size(),k=mid_sizes[w];
    if (mode==7) return pool;
    if (mode==0) return Pool(pool.begin(),pool.begin()+k);
    if (mode==1 || mode==2) {
        Pool out;
        for (int i=0;i<k;++i) {
            const int a=i*n/k,b=(i+1)*n/k;
            out.push_back(mode==1?pool[a+fifth::mix(seed^i)%(b-a)]:pool[i%2==0?i/2:n-1-i/2]);
        }
        return out;
    }
    if (mode==6) {
        std::vector<Pool> bins(9);
        for (Mask m:pool) bins[std::clamp((compressed::ball_sum(m)-58)/17,0,8)].push_back(m);
        return compressed::scatter(bins,k,mode,seed);
    }
    std::vector<int> ix(n);
    std::vector<double> points(n);
    std::iota(ix.begin(),ix.end(),0);
    for (int i=0;i<n;++i) {
        int density=0;
        double rarity=0;
        for (Mask m=pool[i];m;m&=m-1) {
            const int f=frequency[__builtin_ctzll(m)];
            density+=f; rarity+=1./f;
        }
        const double j=fifth::jitter(pool[i],seed);
        if (mode==3) points[i]=.016*density+.37*j-.006*i;
        else if (mode==4) points[i]=3.7*rarity+.40*j;
        else points[i]=j+(i%2==0?.9:-.8)*density/n;
    }
    broad::trim_with_key(pool,ix,k,points);
    Pool out;
    for (int i:ix) out.push_back(pool[i]);
    return out;
}

Ten lightweight(const Pool& pool,int method,Mask seed) {
    const int n=pool.size();
    Ten out{};
    if (method==0) std::copy_n(pool.begin(),10,out.begin());
    else if (method==1) return review::choose(pool,0,seed);
    else if (method==2) return review::choose(pool,1,seed);
    else if (method==3) {
        for (int i=0;i<10;++i) out[i]=pool[i*n/10];
    } else if (method==4) {
        const int offset=fifth::mix(seed)%n;
        for (int i=0;i<10;++i) out[i]=pool[(offset+i*n/10)%n];
    } else if (method==5) {
        for (int i=0;i<10;++i) out[i]=pool[i%2==0?i/2:n-1-i/2];
    } else if (method==6) {
        for (int i=0;i<5;++i) out[i]=pool[i];
        for (int i=0;i<5;++i) {
            const int a=5+i*(n-5)/5,b=5+(i+1)*(n-5)/5;
            out[5+i]=pool[a+fifth::mix(seed^i)%(b-a)];
        }
    } else {
        const int start=fifth::mix(seed)%n;
        int stride=1+fifth::mix(seed^0x1fee2ULL)%n;
        while (std::gcd(stride,n)!=1) ++stride;
        for (int i=0;i<10;++i) out[i]=pool[(start+i*stride)%n];
    }
    return out;
}

Ten choose(const Pool& pool,const std::vector<ProbeBits>& probes,int method,Mask seed) {
    if (method<8) return lightweight(pool,method,seed);
    const int n=pool.size();
    Ten out{};
    std::array<int,192> total{},worst{},pairs{},jitter{};
    std::array<bool,192> selected{};
    for (int i=0;i<n;++i) jitter[i]=fifth::mix(seed^pool[i])%71;
    ProbeBits covered{};
    Mask used_numbers=0;
    for (int pick=0;pick<10;++pick) {
        int best=-1,best_cost=0;
        if (pick==0 && method<16 && method%2==0) best=0;
        else for (int i=0;i<n;++i) if (!selected[i]) {
            int cost;
            if (method<=9) cost=total[i]+jitter[i]+i*12/n;
            else if (method<=11) cost=2*worst[i]+total[i]+jitter[i];
            else if (method<=13) cost=total[i]+24*pairs[i]-9*count(pool[i]&~used_numbers)+jitter[i];
            else if (method<=15) cost=(pick%2==0?total[i]:2*worst[i])-12*count(pool[i]&~used_numbers)+jitter[i];
            else {
                int new_scenes=0;
                for (int w=0;w<3;++w) new_scenes+=count(probes[i][w]&~covered[w]);
                cost=(method%2==0?total[i]/2:total[i])-new_scenes*(method<18?90:190)+jitter[i];
            }
            if (best<0 || cost<best_cost) {best=i;best_cost=cost;}
        }
        selected[best]=true;
        out[pick]=pool[best];
        used_numbers|=out[pick];
        if (method>=16) for (int w=0;w<3;++w) covered[w]|=probes[best][w];
        for (int i=0;i<n;++i) {
            const int shared=count(out[pick]&pool[i]), event=risk[shared]/64;
            total[i]+=event;
            worst[i]=std::max(worst[i],event);
            pairs[i]+=shared*(shared-1)/2;
        }
    }
    return out;
}
}  // namespace rounds

int main() {
    using namespace rounds;
    if (risk.front()!=400 || risk.back()!=194130) return 2;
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
        const ProbeBank probes(raw,seed^0x62c48738bULL);

        std::vector<Pool> firsts,middles;
        std::vector<broad::FinalCase> outputs;
        firsts.reserve(500);
        middles.reserve(4000);
        outputs.reserve(n);
        std::unordered_set<Mask> fingerprints;
        fingerprints.reserve(n*2);
        auto current=ids.begin();
        for (int rank=0;rank<5 && current!=ids.end();++rank) {
            if (*current>=(rank+1)*16000) continue;
            const auto bins=focus10::groups(ranked[rank],points,panels[1].mask);
            for (int scope=0;scope<10 && current!=ids.end();++scope) for (int w=0;w<10 && current!=ids.end();++w) {
                const int group=rank*16000+scope*1600+w*160;
                if (*current>=group+160) continue;
                const Mask fs=seed^((rank+1)*0x571fcd5bULL)^((scope+1)*0xb879064ULL)^((w+1)*0x5159b11ULL);
                firsts.push_back(rounds::first(ranked,bins,rank,scope,w,fs));
                const auto frequency=review::counts(firsts.back());
                for (int m=0;m<8 && current!=ids.end();++m) {
                    const int block=group+m*20;
                    if (*current>=block+20) continue;
                    const Mask ms=fs^((m+1)*0x33b68fccULL);
                    middles.push_back(rounds::middle(firsts.back(),frequency,w,m,ms));
                    std::vector<ProbeBits> potential;
                    auto probe_id=std::lower_bound(current,ids.end(),block+16);
                    if (probe_id!=ids.end() && *probe_id<block+20) {
                        for (Mask game:middles.back()) potential.push_back(probes.get(game));
                    }
                    while (current!=ids.end() && *current<block+20) {
                        if (*current<block) return 2;
                        const int method=*current-block;
                        auto ten=rounds::choose(middles.back(),potential,method,ms^((method+1)*0x1c55547bULL));
                        outputs.push_back({int(firsts.size()-1),int(middles.size()-1),ten});
                        const auto sig=compressed::set_fingerprint(ten);
                        fingerprints.insert(fifth::mix(sig[0])^sig[1]);
                        ++current;
                    }
                }
            }
        }
        if (outputs.size()!=ids.size()) return 2;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        std::cout<<hash(raw)<<' '<<broad::commitment(outputs,firsts,middles)<<' '<<fingerprints.size()<<'\n'<<std::flush;
        int check;
        if (!(std::cin>>check) || check!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || count(bonus)!=1 || bonus>>45 || (main&bonus)) return 2;
        review::byte_counts(raw,main,bonus);
        std::cout<<compressed::packed_grade(final3441,main,bonus)<<' '
                 <<compressed::packed_grade(uniform,main,bonus)<<' '
                 <<compressed::packed_grade(control_final,main,bonus)<<'\n';
        for (const Ten* control:std::array<const Ten*,3>{&final3441,&uniform,&control_final}) {
            for (Mask game:*control) std::cout<<game<<' ';
            std::cout<<'\n';
        }
        std::vector<int> audited;
        for (int i=0;i<n;++i) {
            const auto& r=outputs[i];
            const int score=compressed::packed_grade(r.games,main,bonus);
            std::cout<<score<<' ';
            const int id=ids[i];
            if (!search || (id%3==rep && (id*37+11+rep*23)%250==draw-1001) || score%1331>0) audited.push_back(i);
        }
        std::cout<<'\n'<<audited.size()<<'\n';
        for (int i:audited) {
            const auto& c=outputs[i];
            for (Mask m:c.games) {
                if (std::find(middles[c.stage2].begin(),middles[c.stage2].end(),m)==middles[c.stage2].end() ||
                    std::find(firsts[c.stage1].begin(),firsts[c.stage1].end(),m)==firsts[c.stage1].end())
                    throw std::runtime_error("final ticket not in earlier stages");
            }
            std::cout<<ids[i]<<' ';
            for (Mask m:c.games) std::cout<<m<<' ';
            std::cout<<'\n';
        }
        std::cout<<std::flush;
    }
    return std::cin.eof()?0:1;
}
