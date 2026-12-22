#include "driver_10000.cpp"

namespace trade {
constexpr int variants=50, first_modes=10, middle_modes=5, final_modes=8, per_pool=400, cases=20000;
constexpr std::array<int,5> keep{6600,7800,9000,10200,11400};
constexpr std::array<int,10> sizes{88,88,88,88,88,112,176,264,512,768};
constexpr std::array<int,5> trims{768,24,40,64,128};
using review::Ten;

std::array<Pool,variants> raw_variants(const std::array<Pool,25>& old,const Pool& uniform,const Pool& focus_bank,
        const review::Points& points,Mask focus,Mask seed) {
    std::array<Pool,variants> result;
    std::copy(old.begin(),old.end(),result.begin());
    for (int family=0;family<5;++family) {
        const auto& source=old[family<4?9:22];
        const Mask salt=seed^((family+1)*0xc8872aa2aULL);
        const auto parent=review::ordered(source,[&](Mask m) {
            const auto& e=points.at(m);
            return fifth::jitter(m,salt)+.23*review::stable(e)+.12*review::forecast(e);
        });
        Pool bank;
        std::unordered_set<Mask> seen;
        seen.reserve(30000);
        const auto add=[&](const Pool& p) {
            for (Mask m:p) if (seen.insert(m).second) bank.push_back(m);
        };
        switch (family) {
            case 0: add(uniform);break;
            case 1: add(old[4]);add(old[2]);break;
            case 2: add(old[22]);add(old[24]);break;
            case 3: add(uniform);add(focus_bank);add(old[18]);break;
            default:add(old[9]);add(old[4]);break;
        }
        const auto replacement=review::ordered(bank,[&](Mask m) {
            const auto& e=points.at(m);
            const double noise=fifth::jitter(m,salt^0x4470e1bdULL);
            if (family==0) return noise;
            if (family==1) return noise+.46*review::stable(e)+.10*review::forecast(e);
            if (family==2) return noise+.31*e.common+.16*review::forecast(e);
            if (family==3) return noise+.23*review::forecast(e)-.27*std::abs(count(m&focus)-3);
            return noise+.30*review::forecast(e)-.12*e.common;
        });
        for (int i=0;i<5;++i) result[25+family*5+i]=review::combine(parent,replacement,keep[i]);
    }
    return result;
}

Pool first(const review::Orders& ranks,Mask focus,int mode,Mask seed) {
    const auto& common=ranks.common;
    const int n=sizes[mode];
    if (mode==8 || mode==9) return Pool(ranks.random.begin()+24,ranks.random.begin()+24+n);
    if (mode==3 || mode==7) {
        std::vector<Pool> bins(32);
        for (Mask m:common) {
            const int odd=count(m&0x155555555555ULL);
            const int band=std::clamp((compressed::ball_sum(m)-70)/32,0,3);
            const int edge=mode==3 ? odd : count(m&focus);
            bins[edge*4+band].push_back(m);
        }
        return compressed::scatter(bins,n,mode,seed);
    }
    if (mode==4 || mode==6) {
        Pool out;
        out.reserve(n);
        for (int i=0;i<n;++i) {
            const int a=i*size/n,b=(i+1)*size/n;
            out.push_back(common[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    Pool out;
    out.reserve(n);
    Membership used;
    const std::array<const Pool*,3> rankings{&common,&ranks.past,&ranks.random};
    std::array<int,3> positions{};
    if (mode==1) positions={800+int(fifth::mix(seed)%420),4450+int(fifth::mix(seed^44)%720),0};
    else if (mode==2) positions={2400+int(fifth::mix(seed)%600),7900+int(fifth::mix(seed^44)%920),0};
    else positions={350,2100,5650};
    for (int i=0;int(out.size())<n;++i) {
        const int arm=i%(mode==5?3:2);
        const auto m=(*rankings[arm])[positions[arm]++];
        if (used.add(m)) out.push_back(m);
    }
    return out;
}

Pool middle(const Pool& pool,const review::Frequencies& frequencies,const review::Points& points,int mode,Mask seed) {
    if (mode==0 || int(pool.size())<=trims[mode]) return pool;
    const int n=pool.size(),m=trims[mode];
    if (mode==1 || mode==4) {
        const int buckets=mode==1?8:12;
        std::vector<Pool> bins(buckets);
        for (int i=0;i<n;++i) {
            const int k=mode==1 ? i*buckets/n : std::clamp((compressed::ball_sum(pool[i])-54)/15,0,11);
            bins[k].push_back(pool[i]);
        }
        return compressed::scatter(bins,m,mode,seed);
    }
    if (mode==2) {
        Pool out;
        const int offset=fifth::mix(seed)%n;
        for (int i=0;i<m;++i) out.push_back(pool[(offset+i*n/m)%n]);
        return out;
    }
    auto order=review::ordered(pool,[&](Mask ticket){
        const auto& e=points.at(ticket);
        double rarity=0;
        for (Mask m=ticket;m;m&=m-1) rarity+=1./frequencies[__builtin_ctzll(m)];
        return fifth::jitter(ticket,seed)+2.8*rarity+.20*review::stable(e);
    });
    order.resize(m);
    return order;
}

Ten choose(const Pool& pool,int mode,Mask seed) {
    const int n=pool.size();
    Ten result{};
    if (mode==0 || mode==1 || mode==7) {
        if (mode==7) {
            for (int i=0;i<10;++i) result[i]=pool[i*n/10];
            return result;
        }
        return review::choose(pool,mode,seed);
    }
    std::vector<int> single(n),repeated_pairs(n),repeated_triples(n),maximum(n),index_noise(n);
    std::vector<bool> used(n);
    Mask coverage=0;
    for (int i=0;i<n;++i) index_noise[i]=fifth::mix(pool[i]^seed)%101;
    for (int t=0;t<10;++t) {
        int best=-1,score=0;
        for (int i=0;i<n;++i) if (!used[i]) {
            int cost;
            switch (mode) {
                case 2:cost=85*repeated_pairs[i]+7*single[i]+i*60/n+index_noise[i];break;
                case 3:cost=110*maximum[i]+19*single[i]-23*count(pool[i]&~coverage)+index_noise[i];break;
                case 4:cost=350*repeated_triples[i]-19*single[i]+index_noise[i];break;
                case 5:cost=(t<5?68*repeated_pairs[i]:-22*count(pool[i]&~coverage))+index_noise[i];break;
                default:cost=80*repeated_triples[i]+13*single[i]+(t%2==0?i:n-1-i)*110/n+index_noise[i];
            }
            if (best<0 || cost<score) {best=i;score=cost;}
        }
        used[best]=true;
        result[t]=pool[best];
        coverage|=result[t];
        for (int i=0;i<n;++i) {
            const int shared=count(result[t]&pool[i]);
            single[i]+=shared;
            repeated_pairs[i]+=shared*(shared-1)/2;
            repeated_triples[i]+=shared*(shared-1)*(shared-2)/6;
            maximum[i]=std::max(maximum[i],shared);
        }
    }
    return result;
}
}  // namespace trade

int main() {
    using namespace trade;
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

        std::mt19937_64 bank_random(seed^0xcc2573092bULL);
        const Pool uniform=ref::unique_by_slot([&](int){return fourth::uniform(bank_random);});
        const Pool focus_bank=ref::unique_by_slot([&](int i) {
            const int type=i%4;
            return type<2?panels[1].sample(type==0?2:4,bank_random):panels[0].sample(type==2?2:5,bank_random);
        });
        const auto points=review::evidence(roots,consensus,history,focus_bank,uniform);
        const auto old_raw=review::raw_variants(roots,focus_bank,uniform,points,panels[1],seed^0x845956efULL);
        const auto raws=raw_variants(old_raw,uniform,focus_bank,points,panels[1].mask,seed);

        const compressed::PoolOrdering ten1329(raws[9],history,consensus,recent,root_seed);
        const auto groups10=broad::shapes(ten1329.ranked[2],panels[1].mask,consensus);
        const Pool ten1329_first=broad::initial(ten1329,groups10,2,0,4,previous_salt);
        const Pool ten1329_mid=broad::middle(ten1329_first,4,4,previous_salt^(5*0x41e79c33ULL));
        const Ten ten1329_final=broad::select(ten1329_mid,broad::overlaps(ten1329_mid),8,4,previous_salt);

        std::vector<Pool> firsts,middles;
        std::vector<broad::FinalCase> results;
        firsts.reserve(500);
        middles.reserve(2500);
        results.reserve(n);
        std::set<std::array<Mask,2>> unique;
        auto current=ids.begin();
        for (int r=0;r<variants && current!=ids.end();++r) {
            if (*current>=(r+1)*per_pool) continue;
            const Mask salt=seed^((r+1)*0xd5b2f1679ULL);
            const review::Orders ranks(raws[r],points,salt);
            const Mask memory_salt=seed^(23*0xd5b2f1679ULL);
            const review::Orders old_ranks(raws[r],points,memory_salt);
            for (int f=0;f<first_modes && current!=ids.end();++f) {
                const int first_id=r*per_pool+f*40;
                if (*current>=first_id+40) continue;
                const Mask fs=f==0 ? memory_salt^(2*0xa31d059ULL) : salt^((f+1)*0x70b1d0dbULL);
                firsts.push_back(f==0 ? review::first(old_ranks,panels[1].mask,1,fs) : trade::first(ranks,panels[1].mask,f,fs));
                const auto frequency=review::counts(firsts.back());
                for (int m=0;m<middle_modes && current!=ids.end();++m) {
                    const int mid_id=first_id+m*final_modes;
                    if (*current>=mid_id+final_modes) continue;
                    const Mask ms=f==0 && m==0 ? fs^(3*0x2ce8282bULL) : fs^((m+1)*0x6cc6ec9ULL);
                    middles.push_back(trade::middle(firsts.back(),frequency,points,m,ms));
                    while (current!=ids.end() && *current<mid_id+final_modes) {
                        if (*current<mid_id) return 2;
                        const int selection=*current-mid_id;
                        const auto ten=(f==0 && m==0 && selection==1)
                            ? review::choose(middles.back(),1,ms^(2*0x7a6fa23ULL))
                            : choose(middles.back(),selection,ms^((selection+1)*0xc2cb0acULL));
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
        for (const auto& raw:raws) std::cout<<hash(raw)<<' ';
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
                 <<compressed::packed_grade(ten1329_final,main,bonus)<<'\n';
        for (const auto& raw:raws) review::byte_counts(raw,main,bonus);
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
