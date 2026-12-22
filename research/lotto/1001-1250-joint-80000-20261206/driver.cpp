#include "driver_varied40000.cpp"

namespace joint {
constexpr int cases=80000, raw_count=100, per_raw=800;
constexpr std::array<int,10> retained{0,1200,2400,3600,4800,6000,7200,8400,9600,10800};
constexpr std::array<int,10> first_sizes{76,88,112,128,144,160,192,224,256,384};
constexpr std::array<int,10> middle_sizes{16,20,24,28,36,48,56,64,96,384};
using varied::Ten;

class Features {
    const prequential::HistoryIndex& history;
    const std::vector<Membership>& consensus;
    review::Points cache;
public:
    Features(const prequential::HistoryIndex& past,const std::vector<Membership>& pools):history(past),consensus(pools) {
        cache.reserve(190000);
    }
    const review::Evidence& get(Mask ticket) {
        const auto old=cache.find(ticket);
        if (old!=cache.end()) return old->second;
        int support=0;
        for (const auto& p:consensus) support+=p.contains(ticket);
        const auto hits=history.hits(ticket);
        return cache.emplace(ticket,review::Evidence{double(hits[0]),hits[1]/2.,hits[2]/3.,support}).first->second;
    }
};

Pool restore18401(const Pool& raw10,const Pool& raw759,const std::array<const Pool*,10>& roots,
                  const prequential::HistoryIndex& history,Mask seed) {
    const Mask salt=seed^(5*0xd5619035ULL);
    const std::array<const Pool*,5> sources{&raw10,&raw759,roots[4],roots[5],roots[9]};
    Pool bank;
    std::unordered_set<Mask> seen;
    seen.reserve(36000);
    for (int i=0;i<size && bank.size()<30000;++i) {
        for (const auto* p:sources) if (seen.insert((*p)[i]).second) bank.push_back((*p)[i]);
    }
    const auto sorted=review::ordered(bank,[&](Mask ticket) {
        const auto h=history.hits(ticket);
        const double r=h[0],m=h[1]/2.,l=h[2]/3.;
        return fifth::jitter(ticket,salt^0x1984fecULL)+1.08*std::min({r,m,l})+.22*(r+m+l);
    });
    const auto parent=review::ordered(raw10,[&](Mask ticket){return fifth::jitter(ticket,salt^0xe840932ULL);});
    return review::combine(parent,sorted,9600);
}

third::Panel empirical_panel(const Pool& history,int first,int last,int size,Mask seed) {
    std::array<int,45> freq{},balls{};
    std::iota(balls.begin(),balls.end(),0);
    for (int i=first;i<last;++i) {
        for (Mask m=history[i];m;m&=m-1) ++freq[__builtin_ctzll(m)];
    }
    std::sort(balls.begin(),balls.end(),[&](int a,int b){
        const int pa=13*freq[a]+int(fifth::mix(seed^a)%31),pb=13*freq[b]+int(fifth::mix(seed^b)%31);
        return std::pair(pa,-a)>std::pair(pb,-b);
    });
    Mask mask=0;
    for (int i=0;i<size;++i) mask|=Mask{1}<<balls[i];
    return third::Panel(mask);
}

std::array<Pool,raw_count> raw_variants(const Pool& raw10,const Pool& raw759,const Pool& raw18401,
        const std::array<const Pool*,10>& roots,const std::vector<third::Panel>& panels,const Pool& past,
        Features& features,Mask seed) {
    std::array<Pool,raw_count> out;
    const auto recent=empirical_panel(past,0,52,19,seed^0x5019ceULL);
    const auto middle=empirical_panel(past,52,156,21,seed^0x7045c1ULL);
    const auto distant=empirical_panel(past,156,312,24,seed^0xb4eac2ULL);
    const varied::WeightedPairs pairs(past);
    for (int family=0;family<10;++family) {
        const Mask salt=seed^((family+1)*0x619a45b937ULL);
        std::mt19937_64 rng(salt);
        Pool sampled;
        std::unordered_set<Mask> seen;
        seen.reserve(32000);
        const auto add=[&](Mask ticket){if (seen.insert(ticket).second) sampled.push_back(ticket);};
        if (family==5 || family==8 || family==9) {
            const std::array<const Pool*,5> anchors{&raw18401,&raw10,&raw759,roots[4],roots[9]};
            for (int i=0;i<size && sampled.size()<22000;++i) {
                for (const auto* pool:anchors) add((*pool)[i]);
            }
        }
        int tries=0;
        while (sampled.size()<20000) {
            if (++tries>1000000) throw std::runtime_error("raw donor bank exhausted");
            const int i=sampled.size();
            Mask game;
            switch (family) {
                case 0:game=recent.sample(i%4==0?3:i%4==1?4:5,rng);break;
                case 1:game=distant.sample(i%3==0?1:i%3==1?3:5,rng);break;
                case 2:game=(i%2==0?recent:middle).sample(i%4<2?2:5,rng);break;
                case 3:game=pairs.ticket(rng,i%3!=2);break;
                case 4:{
                    const int phase=i%3;
                    const int from=phase==0?0:phase==1?52:156;
                    const int length=phase==0?52:phase==1?104:156;
                    game=fourth::mutate(past[from+fourth::index(rng,length)],1+i%4,rng);
                    break;
                }
                case 6:{
                    game=fourth::uniform(rng);
                    const Mask ref=past[fourth::index(rng,i%3==0?52:312)];
                    const int distance=std::abs(compressed::ball_sum(game)-compressed::ball_sum(ref));
                    const int parity=std::abs(count(game&0x155555555555ULL)-count(ref&0x155555555555ULL));
                    if (distance>16+int(i%3)*12 || parity>1) continue;
                    break;
                }
                case 7:{
                    const Mask anchor=past[fourth::index(rng,104)];
                    const Mask donor=past[104+fourth::index(rng,208)];
                    if (i%4==0) game=fourth::uniform(rng);
                    else if (i%4==1) game=fifth::crossover(anchor,donor,rng);
                    else game=panels[i%4].sample(i%4==2?2:4,rng);
                    break;
                }
                default:game=fourth::uniform(rng);
            }
            add(game);
        }
        const auto bank=review::ordered(sampled,[&](Mask m) {
            const double noise=fifth::jitter(m,salt^0xa0761d3ULL);
            if (family==0 || family==1 || family==3 || family==6) return noise;
            const auto& e=features.get(m);
            if (family==2) return noise+.30*e.recent+.16*e.middle;
            if (family==4) return noise+.58*review::stable(e)+.11*e.long_term;
            if (family==5) return noise+.86*review::stable(e)+.31*review::forecast(e)+.10*e.common;
            if (family==7) return noise+.31*e.middle+.29*e.long_term-.17*std::abs(e.recent-e.middle);
            if (family==8) return noise+.46*review::forecast(e)+.40*e.common;
            return noise+.38*review::forecast(e)-.26*std::abs(e.recent-e.long_term)+.12*review::stable(e);
        });
        const auto& parent_pool=(family==1 || family==3 || family==6)?raw759:family==8?raw18401:raw10;
        const auto parent=review::ordered(parent_pool,[&](Mask ticket) {
            return fifth::jitter(ticket,salt^0xfc9dd1ULL);
        });
        for (int j=0;j<10;++j) out[family*10+j]=review::combine(parent,bank,retained[j]);
    }
    return out;
}

struct Order {
    Pool ranked,random;
    Order(const Pool& raw,Features& features,bool use_rank,Mask seed):random(raw) {
        std::mt19937_64 rng(seed);
        std::shuffle(random.begin(),random.end(),rng);
        if (use_rank) ranked=review::ordered(raw,[&](Mask ticket) {
            const auto& e=features.get(ticket);
            return fifth::jitter(ticket,seed^0xa2e95fULL)+.36*e.common+.62*review::forecast(e)+.14*review::stable(e);
        });
    }
};

Pool first(const Order& order,Mask focus,int scope,Mask seed) {
    const int n=first_sizes[scope];
    const auto& ranked=order.ranked;
    if (scope==0 || scope==1 || scope==9) {
        const int from=scope==0 ? 1040 : scope==1 ? 0 : 520;
        if (scope==9) return Pool(order.random.begin()+from,order.random.begin()+from+n);
        return Pool(ranked.begin()+from,ranked.begin()+from+n);
    }
    if (scope==2 || scope==5 || scope==8) {
        std::vector<Pool> bins(scope==2?35:scope==5?49:28);
        for (auto m:ranked) {
            const int sum=compressed::ball_sum(m);
            const int bin=scope==2?count(m&focus)*5+std::clamp((sum-65)/28,0,4):
                scope==5?count(m&0x7fffULL)*7+count((m>>15)&0x7fffULL):
                count(m&0x155555555555ULL)*4+std::clamp((sum-72)/34,0,3);
            bins[bin].push_back(m);
        }
        return compressed::scatter(bins,n,scope,seed);
    }
    Pool out;
    out.reserve(n);
    if (scope==3 || scope==6) {
        const int limit=scope==3?3400:size;
        for (int i=0;i<n;++i) {
            const int a=i*limit/n,b=(i+1)*limit/n;
            out.push_back(ranked[a+fifth::mix(seed^i)%(b-a)]);
        }
    } else {
        Membership seen;
        int a=scope==4?0:1120,b=scope==4?2600:8800;
        for (int i=0;int(out.size())<n;++i) {
            const auto m=i%3<2?ranked[a++]:order.random[b++];
            if (seen.add(m)) out.push_back(m);
        }
    }
    return out;
}

Pool middle(const Pool& first,const review::Frequencies& counts,Features& features,int policy,Mask seed) {
    const int n=first.size(),k=std::min(n,middle_sizes[policy]);
    if (n==k) return first;
    if (policy==0) return Pool(first.begin(),first.begin()+k);
    if (policy==4) {
        Pool out;
        for (int i=0;i<k;++i) {
            const int a=i*n/k,b=(i+1)*n/k;
            out.push_back(first[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    if (policy==6) {
        std::vector<Pool> bins(8);
        for (Mask m:first) bins[std::clamp((compressed::ball_sum(m)-57)/21,0,7)].push_back(m);
        return compressed::scatter(bins,k,policy,seed);
    }
    if (policy==7) {
        Pool out;
        for (int i=0;i<k;++i) out.push_back(first[i%2==0?i/2:n-1-i/2]);
        return out;
    }
    std::vector<double> score(n);
    std::vector<int> ix(n);
    std::iota(ix.begin(),ix.end(),0);
    for (int i=0;i<n;++i) {
        const Mask game=first[i];
        double rare=0,dense=0;
        for (Mask m=game;m;m&=m-1) {
            const int f=counts[__builtin_ctzll(m)];
            rare+=1./f;
            dense+=f;
        }
        const double j=fifth::jitter(game,seed);
        if (policy==1 || policy==2) score[i]=.018*dense+.32*j-.008*i;
        else if (policy==3) score[i]=3.3*rare+.40*j-.07*i/n;
        else if (policy==5) score[i]=j+.52*review::forecast(features.get(game));
        else score[i]=j+(i%2==0?.85:-.80)*dense/n;
    }
    broad::trim_with_key(first,ix,k,score);
    Pool out;
    for (int i:ix) out.push_back(first[i]);
    return out;
}

Ten pick(const Pool& pool,int method,Mask seed) {
    const int n=pool.size();
    Ten out{};
    if (method==0) {std::copy_n(pool.begin(),10,out.begin());return out;}
    if (method==1) return review::choose(pool,0,seed);
    if (method==2) return review::choose(pool,3,seed);
    if (method==3) {
        const int offset=fifth::mix(seed)%n;
        for (int i=0;i<10;++i) out[i]=pool[(offset+i*n/10)%n];
        return out;
    }
    if (method==7) {
        for (int i=0;i<4;++i) out[i]=pool[i];
        for (int i=0;i<6;++i) {
            const int a=4+i*(n-4)/6,b=4+(i+1)*(n-4)/6;
            out[4+i]=pool[a+fifth::mix(seed^i)%(b-a)];
        }
        return out;
    }
    std::vector<int> sums(n),repeats(n),maximal(n),jitter(n);
    std::vector<bool> used(n);
    Mask coverage=0;
    for (int i=0;i<n;++i) jitter[i]=fifth::mix(pool[i]^seed)%89;
    for (int k=0;k<10;++k) {
        int best=-1,best_cost=0;
        for (int i=0;i<n;++i) if (!used[i]) {
            const int unseen=count(pool[i]&~coverage);
            const int cost=jitter[i]+(method==4 ? 110*repeats[i]+13*sums[i] :
                method==5 ? 145*maximal[i]+17*sums[i]-21*unseen :
                (k%2==0?90*repeats[i]+5*i:12*sums[i]-32*unseen));
            if (best<0 || cost<best_cost) {best=i;best_cost=cost;}
        }
        used[best]=true;
        out[k]=pool[best]; coverage|=out[k];
        for (int i=0;i<n;++i) {
            const int overlap=count(pool[best]&pool[i]);
            sums[i]+=overlap;
            repeats[i]+=overlap*(overlap-1)/2;
            maximal[i]=std::max(maximal[i],overlap);
        }
    }
    return out;
}
}  // namespace joint

int main() {
    using namespace joint;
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
        const Pool raw18401=joint::restore18401(raw,*roots[0],roots,history,seed);
        const Mask remembered_seed=seed^(24*0x1b0fcc49dULL);
        const varied::Ranking rank18401(raw18401,history,consensus,true,remembered_seed);
        const Pool first18401=varied::first(rank18401,panels[1].mask,0,remembered_seed^0xbc5f6f2ULL);
        const Pool mid18401=varied::middle(first18401,review::counts(first18401),0,remembered_seed^0xbc5f6f2ULL^0x5f257e7ULL);
        Ten final18401{};
        std::copy_n(mid18401.begin(),10,final18401.begin());
        joint::Features features(history,consensus);
        const auto raws=joint::raw_variants(raw,*roots[0],raw18401,roots,panels,past,features,seed);

        std::vector<Pool> firsts,middles;
        std::vector<broad::FinalCase> results;
        firsts.reserve(1000);
        middles.reserve(10000);
        results.reserve(n);
        std::set<std::array<Mask,2>> unique;
        auto current=ids.begin();
        for (int r=0;r<raw_count && current!=ids.end();++r) {
            if (*current>=(r+1)*per_raw) continue;
            const Mask raw_seed=seed^((r+1)*0xb5bca7110ULL);
            bool needs_order=false;
            for (auto it=current;it!=ids.end() && *it<(r+1)*per_raw;++it) {
                if (*it%per_raw/80!=9) {needs_order=true;break;}
            }
            const Order order(raws[r],features,needs_order,raw_seed);
            for (int scope=0;scope<10 && current!=ids.end();++scope) {
                const int group=r*per_raw+scope*80;
                if (*current>=group+80) continue;
                const Mask fs=raw_seed^((scope+1)*0xdbfe1a9ULL);
                firsts.push_back(joint::first(order,panels[1].mask,scope,fs));
                const auto freq=review::counts(firsts.back());
                for (int m=0;m<10 && current!=ids.end();++m) {
                    const int block=group+m*8;
                    if (*current>=block+8) continue;
                    const Mask ms=fs^((m+1)*0x142fbc31ULL);
                    middles.push_back(joint::middle(firsts.back(),freq,features,m,ms));
                    while (current!=ids.end() && *current<block+8) {
                        if (*current<block) return 2;
                        const int f=*current-block;
                        const auto ten=pick(middles.back(),f,ms^((f+1)*0xe5fda13ULL));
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
        std::cout<<hash(raw)<<' '<<hash(raw18401)<<' ';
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
        std::cout<<compressed::packed_grade(final3441,main,bonus)<<' ';
        review::byte_counts(raw18401,main,bonus);
        std::cout<<compressed::packed_grade(final18401,main,bonus)<<'\n';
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
