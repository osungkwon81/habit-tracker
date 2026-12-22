#include "driver_32000.cpp"

namespace last {
constexpr int case_count=64000;
constexpr int per_source=6400;
constexpr std::array<int,4> prior_cases{8049,1329,14865,16829};
using broad::FinalCase;
using broad::Ten;

std::array<int,45> frequency(const Pool& pool) {
    std::array<int,45> frequency{};
    for (Mask game:pool) for (;game;game&=game-1) ++frequency[__builtin_ctzll(game)];
    return frequency;
}

Pool trim(const Pool& first,const std::array<int,45>& frequency,int config,int policy,Mask seed) {
    const int n=first.size(),m=broad::middle_sizes[config];
    std::vector<int> positions(n);
    std::iota(positions.begin(),positions.end(),0);
    if (policy==0) {
        Pool middle;
        middle.reserve(m);
        const int offset=fifth::mix(seed)%n;
        for (int i=0;i<m;++i) middle.push_back(first[(offset+(i/2+i%2*(m/2))*n/m)%n]);
        return middle;
    }
    std::vector<double> points(n);
    for (int i=0;i<n;++i) {
        const Mask game=first[i];
        double scarcity=0,concentration=0;
        for (Mask bits=game;bits;bits&=bits-1) {
            const int f=frequency[__builtin_ctzll(bits)];
            scarcity+=1./f;
            concentration+=f;
        }
        const double noise=fifth::jitter(game,seed);
        switch (policy) {
            case 1: points[i]=6*scarcity+.2*noise-.003*i; break;
            case 2: points[i]=.012*concentration+.65*noise; break;
            case 3: points[i]=count(game&first.front())*.24+noise-.004*i; break;
            default: points[i]=noise+.5*(i%2==0 ? 1.-double(i)/n : double(i)/n); break;
        }
    }
    broad::trim_with_key(first,positions,m,points);
    Pool middle;
    middle.reserve(m);
    for (int i:positions) middle.push_back(first[i]);
    return middle;
}

Ten choose(const Pool& middle,const broad::Overlaps& shared,int policy,Mask seed) {
    const int n=middle.size();
    Ten final{};
    if (policy==3) {
        for (int i=0;i<10;++i) {
            const int a=i*n/10,b=(i+1)*n/10;
            final[i]=middle[a+fifth::mix(seed^((i+1)*0x82cc234dULL))%(b-a)];
        }
        return final;
    }
    std::array<int,broad::max_middle> overlap{},pair_overlap{},heavy_overlap{},order{};
    std::array<bool,broad::max_middle> used{};
    for (int i=0;i<n;++i) order[i]=fifth::mix(middle[i]^seed)%31;
    Mask numbers=0;
    for (int slot=0;slot<10;++slot) {
        int best=-1,best_score=0;
        for (int i=0;i<n;++i) {
            if (used[i]) continue;
            int score;
            switch (policy) {
                case 0: score=18*pair_overlap[i]+3*overlap[i]+2*i+order[i]; break;
                case 1: score=36*heavy_overlap[i]+5*overlap[i]-9*count(middle[i]&~numbers)+order[i]; break;
                default: score=70*heavy_overlap[i]-10*overlap[i]+3*i+order[i]; break;
            }
            if (best<0 || score<best_score) {
                best=i;
                best_score=score;
            }
        }
        used[best]=true;
        final[slot]=middle[best];
        numbers|=middle[best];
        for (int i=0;i<n;++i) {
            const int common=shared[best][i];
            overlap[i]+=common;
            pair_overlap[i]+=common*(common-1)/2;
            heavy_overlap[i]+=std::max(0,common-2);
        }
    }
    return final;
}

Ten prior_selection(const compressed::PoolOrdering& order,
                    const std::array<std::vector<Pool>,3>& groups,int id,Mask root_seed) {
    const int rank=(id-1)%3200/640,scope=(id-1)%640/80,config=(id-1)%80/10,policy=(id-1)%10;
    const Mask salt=root_seed^((rank+1)*0xe0573c9ULL)^((scope+1)*0xaff76b33ULL)^((config+1)*0xbc981a55ULL);
    const auto first=broad::initial(order,groups,rank,scope,config,salt);
    const auto middle=broad::middle(first,config,policy/2,salt^((policy/2+1)*0x41e79c33ULL));
    return broad::select(middle,broad::overlaps(middle),policy,config,salt);
}

Ten uniform_from_root(const Pool& source,Mask seed) {
    Ten games{};
    std::mt19937_64 random(seed);
    std::uniform_int_distribution<int> number(0,source.size()-1);
    for (auto& game:games) {
        const auto end=std::find(games.begin(),games.end(),Mask{0});
        do { game=source[number(random)]; } while (std::find(games.begin(),end,game)!=end);
    }
    return games;
}

Ten uniform_all(Mask seed) {
    Ten games{};
    std::mt19937_64 random(seed);
    std::uniform_int_distribution<int> number(0,44);
    for (auto& game:games) {
        const auto end=std::find(games.begin(),games.end(),Mask{0});
        do {
            game=0;
            while (count(game)<6) game|=Mask{1}<<number(random);
        } while (std::find(games.begin(),end,game)!=end);
    }
    return games;
}
}  // namespace last

int main() {
    using namespace last;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int selection_size;
    if (!(std::cin>>selection_size) || selection_size<0 || selection_size>case_count) return 2;
    const bool search=selection_size==0;
    std::vector<int> requested(selection_size);
    for (auto& id:requested) if (!(std::cin>>id) || id<0 || id>=case_count) return 2;
    if (!std::is_sorted(requested.begin(),requested.end()) ||
        std::adjacent_find(requested.begin(),requested.end())!=requested.end()) return 2;
    if (search) {
        requested.resize(case_count);
        std::iota(requested.begin(),requested.end(),0);
    }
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
        const compressed::PoolOrdering archive_order(*roots[0],history,consensus,recent,seed^0x91ac1de2ULL);
        const auto& run34=archive_order.ranked[0];
        const Pool short34(run34.begin()+1040,run34.begin()+1128);
        const auto final34=compressed::select(short34)[3];
        const Mask seed4893=seed^(5*0x91ac1de2ULL);
        const compressed::PoolOrdering order4893(*roots[4],history,consensus,recent,seed4893);
        const auto& ordered4893=order4893.ranked[4];
        const auto groups4893=narrowed::initial(order4893,
            narrowed::buckets(ordered4893,panels[1].mask),4,2,2,
            seed4893^(5*0x671b283ULL)^(3*0x8b81a2bULL)^(3*0x4b174dd1ULL));
        const auto control4893=narrowed::run(groups4893,narrowed::distances(groups4893),0,2,2);


        std::array<Ten,8> controls{};
        controls[0]=final34;
        controls[1]=control4893.final;
        controls[6]=uniform_from_root(*roots[0],seed^0x09fd3a88a82ULL);
        controls[7]=uniform_all(seed^0xb78b44739bdULL);

        std::vector<Pool> first,mids;
        std::vector<FinalCase> cases;
        std::set<std::array<Mask,2>> unique;
        first.reserve(search?3200:selection_size);
        mids.reserve(search?16000:selection_size);
        cases.reserve(requested.size());

        auto it=requested.begin();
        for (int s=0;s<10;++s) {
            const Mask root_seed=seed^((s+1)*0x91ac1de2ULL);
            const compressed::PoolOrdering ordering(*roots[s],history,consensus,recent,root_seed);
            for (int rank=0;rank<5;++rank) {
                const int base_id=s*per_source+rank*1280;
                const bool new_in_rank=it!=requested.end() && *it<base_id+1280;
                std::vector<int> prior_indices;
                for (int c=0;c<static_cast<int>(prior_cases.size());++c) {
                    const int i=prior_cases[c]-1;
                    if (i/3200==s && (i%3200)/640==rank) prior_indices.push_back(c);
                }
                if (!new_in_rank && prior_indices.empty()) continue;
                const auto groups=broad::shapes(ordering.ranked[rank],panels[1].mask,consensus);
                for (int c:prior_indices) controls[c+2]=prior_selection(ordering,groups,prior_cases[c],root_seed);
                for (int scope=0;scope<8;++scope) for (int config=0;config<8;++config) {
                    const int block=base_id+(scope*8+config)*20;
                    if (it==requested.end() || *it>=block+20) continue;
                    const Mask salt=root_seed^((rank+1)*0xe0573c9ULL)^((scope+1)*0xaff76b33ULL)^((config+1)*0xbc981a55ULL);
                    first.push_back(broad::initial(ordering,groups,rank,scope,config,salt));
                    const auto f=frequency(first.back());
                    for (int mode=0;mode<5;++mode) {
                        const int first_id=block+mode*4;
                        if (it==requested.end() || *it>=first_id+4) continue;
                        const Mask middle_seed=salt^((mode+1)*0x73e21b49ULL);
                        mids.push_back(trim(first.back(),f,config,mode,middle_seed));
                        const auto shared=broad::overlaps(mids.back());
                        while (it!=requested.end() && *it<first_id+4) {
                            if (*it<first_id) return 2;
                            const auto games=choose(mids.back(),shared,*it-first_id,middle_seed^0xc55af179ULL);
                            unique.insert(compressed::set_fingerprint(games));
                            cases.push_back({static_cast<int>(first.size()-1),static_cast<int>(mids.size()-1),games});
                            ++it;
                        }
                    }
                }
            }
        }
        if (cases.size()!=requested.size()) return 2;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:roots) std::cout<<hash(*p)<<'\n';
        std::cout<<broad::commitment(cases,first,mids)<<' '<<unique.size()<<'\n';
        Pool control_games;
        for (const auto& control:controls) control_games.insert(control_games.end(),control.begin(),control.end());
        std::cout<<hash(control_games)<<'\n';
        std::cout.flush();
        int expected;
        if (!(std::cin>>expected) || expected!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:roots) emit(grade(*p,main,bonus));
        for (const auto& control:controls) std::cout<<compressed::packed_grade(control,main,bonus)<<' ';
        std::cout<<'\n';
        auto has_main=[&](const Pool& pool){return std::find(pool.begin(),pool.end(),main)!=pool.end();};
        std::vector<std::array<int,3>> audited;
        int prev_first=-1,prev_mid=-1;
        bool first_hit=false,mid_hit=false;
        for (int i=0;i<static_cast<int>(cases.size());++i) {
            const auto& c=cases[i];
            const int id=requested[i];
            if (c.stage1!=prev_first) {
                first_hit=consensus[id/per_source].contains(main) && has_main(first[c.stage1]);
                prev_first=c.stage1;
            }
            if (c.stage2!=prev_mid) {
                mid_hit=first_hit && has_main(mids[c.stage2]);
                prev_mid=c.stage2;
            }
            const int score=compressed::packed_grade(c.games,main,bonus);
            std::cout<<score*4+2*int(first_hit)+int(mid_hit)<<' ';
            if (search && (i+1)%per_source==0) std::cout<<'\n';
            if ((!search || (id%3==rep && (37*id+17+rep*23)%250==draw-1001)) || score%1331>0)
                audited.push_back({i,id,score});
        }
        if (!search) std::cout<<'\n';
        std::cout<<audited.size()<<'\n';
        for (const auto& audit:audited) {
            const auto& c=cases[audit[0]];
            const auto& part1=first[c.stage1];
            const auto& part2=mids[c.stage2];
            std::cout<<audit[1]<<' '<<part1.size()<<' '<<part2.size()<<' ';
            for (auto m:part1) std::cout<<m<<' ';
            for (auto m:part2) std::cout<<m<<' ';
            for (auto m:c.games) std::cout<<m<<' ';
            std::cout<<'\n';
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
