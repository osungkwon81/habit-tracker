#include <functional>
#include <unordered_map>
#include <unordered_set>
#include "driver_64000.cpp"
namespace review {
constexpr int variants=25, first_modes=10, middle_modes=5, final_modes=8, per_pool=400, cases=10000;
constexpr std::array<int,5> keep{7200,8400,9600,10800,11400};
constexpr std::array<int,10> sizes{88,88,176,352,256,512,512,1200,12000,512};
constexpr std::array<int,5> trims{24,48,96,192,384};
using broad::Ten;

struct Evidence {
    double recent,middle,long_term;
    int common;
};
using Points=std::unordered_map<Mask,Evidence>;

Pool ordered(const Pool& pool,const std::function<double(Mask)>& point) {
    std::vector<std::pair<double,Mask>> points;
    points.reserve(pool.size());
    for (Mask m:pool) points.emplace_back(-point(m),m);
    std::sort(points.begin(),points.end());
    Pool result;
    result.reserve(pool.size());
    for (auto [score,m]:points) result.push_back(m);
    return result;
}

Points evidence(const std::array<const Pool*,10>& roots,const std::vector<Membership>& references,
                const prequential::HistoryIndex& history,const Pool& extra,const Pool& uniform) {
    Points values;
    values.reserve(100000);
    const auto add=[&](Mask game) {
        if (values.find(game)!=values.end()) return;
        const auto h=history.hits(game);
        int support=0;
        for (const auto& ref:references) support+=ref.contains(game);
        values.emplace(game,Evidence{double(h[0]),h[1]/2.,h[2]/3.,support});
    };
    for (auto pool:roots) for (auto game:*pool) add(game);
    for (auto game:extra) add(game);
    for (auto game:uniform) add(game);
    return values;
}

double forecast(const Evidence& e) { return .48*e.recent+.31*e.middle+.21*e.long_term; }
double stable(const Evidence& e) { return std::min({e.recent,e.middle,e.long_term}); }

Pool combine(const Pool& from,const Pool& bank,int retained) {
    Pool result(from.begin(),from.begin()+retained);
    Membership seen;
    for (auto m:result) seen.add(m);
    for (auto m:bank) {
        if (seen.add(m)) result.push_back(m);
        if (result.size()==size) return result;
    }
    throw std::runtime_error("raw pool incomplete");
}

double weight(int policy,const Evidence& e,Mask game,Mask focus) {
    switch (policy) {
        case 0:return .33*stable(e)+.19*e.common;
        case 1:return .58*forecast(e)-.12*std::abs(e.recent-e.middle);
        case 2:return .38*forecast(e)-.24*e.common;
        case 3:return .30*e.middle+.31*e.long_term-.22*std::abs(count(game&focus)-3);
        default:return .24*e.recent+.12*e.common+.22*std::abs(count(game&focus)-3);
    }
}

std::array<Pool,variants> raw_variants(const std::array<const Pool*,10>& roots,const Pool& focus_bank,
          const Pool& uniform,const Points& points,const third::Panel& focus,Mask seed) {
    std::array<Pool,variants> result;
    constexpr std::array<int,5> sources{0,4,9,2,5};
    constexpr std::array<std::array<int,3>,5> donors{{{4,9,5},{0,2,9},{4,5,0},{9,4,1},{2,0,4}}};
    for (int family=0;family<5;++family) {
        Pool bank;
        std::unordered_set<Mask> used;
        used.reserve(60000);
        for (int j:donors[family]) for (Mask game:*roots[j]) if (used.insert(game).second) bank.push_back(game);
        if (family==2 || family==3) for (Mask game:uniform) if (used.insert(game).second) bank.push_back(game);
        if (family==0 || family==3 || family==4) for (Mask game:focus_bank) if (used.insert(game).second) bank.push_back(game);
        const auto& from=*roots[sources[family]];
        const Mask salt=seed^((family+1)*0xbc01decULL);
        const auto parent=ordered(from,[&](Mask m){return fifth::jitter(m,salt)+weight(family,points.at(m),m,focus.mask);});
        const auto replacement=ordered(bank,[&](Mask m){
            const auto& e=points.at(m);
            return fifth::jitter(m,salt^0xa46cb5ULL)+.77*weight(family,e,m,focus.mask)+.13*stable(e);
        });
        for (int i=0;i<5;++i) result[family*5+i]=combine(parent,replacement,keep[i]);
    }
    return result;
}

struct Orders {
    Pool common,past,random;
    Orders(const Pool& raw,const Points& points,Mask seed) {
        common=ordered(raw,[&](Mask m){const auto& e=points.at(m);
            return fifth::jitter(m,seed)+.45*e.common+.23*e.middle;});
        past=ordered(raw,[&](Mask m){const auto& e=points.at(m);
            return fifth::jitter(m,seed^0xdcc0ebULL)+.55*forecast(e)+.18*stable(e);});
        random=raw;
        std::mt19937_64 rng(seed^0xc6ca58fULL);
        std::shuffle(random.begin(),random.end(),rng);
    }
};

Pool first(const Orders& ranks,Mask focus,int mode,Mask seed) {
    const int n=sizes[mode];
    const Pool& order=ranks.common;
    if (mode==0 || mode==2) return Pool(order.begin()+1040,order.begin()+1040+n);
    if (mode==6 || mode==8) return Pool(ranks.random.begin(),ranks.random.begin()+n);
    if (mode==9) return Pool(ranks.past.begin(),ranks.past.begin()+n);
    if (mode==4 || mode==7) {
        std::vector<Pool> buckets(mode==4?28:36);
        for (Mask m:order) {
            const int bucket=mode==4 ? count(m&focus)*4+std::clamp((compressed::ball_sum(m)-80)/35,0,3)
                : count(m&0x7fffULL)*6+std::min(5,count((m>>15)&0x7fffULL));
            const int index=std::min<int>(buckets.size()-1,bucket);
            buckets[index].push_back(m);
        }
        return compressed::scatter(buckets,n,mode,seed);
    }
    if (mode==3) {
        Pool result;
        result.reserve(n);
        for (int i=0;i<n;++i) {
            const int low=i*size/n, high=(i+1)*size/n;
            result.push_back(order[low+fifth::mix(seed^i)%(high-low)]);
        }
        return result;
    }
    Membership used;
    Pool result;
    int common=mode==1?1040:0,past=mode==1?4800:0;
    for (int j=0;static_cast<int>(result.size())<n;++j) {
        const Mask m=j%2==0?order[common++]:ranks.past[past++];
        if (used.add(m)) result.push_back(m);
    }
    return result;
}

using Frequencies=std::array<int,45>;
Frequencies counts(const Pool& first) {
    Frequencies freqs{};
    for (Mask ticket:first) for (;ticket;ticket&=ticket-1) ++freqs[__builtin_ctzll(ticket)];
    return freqs;
}

Pool middle(const Pool& shortlist,const Frequencies& frequencies,const Points& points,int policy,Mask seed) {
    const int n=shortlist.size(),m=std::min(n,trims[policy]);
    if (n==m) return shortlist;
    if (policy==0) {
        return Pool(shortlist.begin(),shortlist.begin()+m);
    }
    if (policy==1) {
        Pool selected;
        selected.reserve(m);
        for (int i=0;i<m;++i) {
            const int a=i*n/m,b=(i+1)*n/m;
            selected.push_back(shortlist[a+fifth::mix(seed^i)%(b-a)]);
        }
        return selected;
    }
    std::vector<int> positions(n);
    std::vector<double> scores(n);
    std::iota(positions.begin(),positions.end(),0);
    for (int i=0;i<n;++i) {
        Mask game=shortlist[i];
        const auto& e=points.at(game);
        double rarity=0,common=0;
        for (Mask bits=game;bits;bits&=bits-1) {
            const int frequency=frequencies[__builtin_ctzll(bits)];
            rarity+=1./frequency;
            common+=frequency;
        }
        const double j=fifth::jitter(game,seed);
        if (policy==2) scores[i]=4.*rarity+j-.14*i/n;
        else if (policy==3) scores[i]=j+.43*forecast(e)+.18*stable(e);
        else scores[i]=j+(i%2==0?1.:-.5)*common/n+.07*e.common;
    }
    broad::trim_with_key(shortlist,positions,m,scores);
    Pool out;
    out.reserve(m);
    for (int i:positions) out.push_back(shortlist[i]);
    return out;
}

Ten choose(const Pool& middle,int mode,Mask seed) {
    const int n=middle.size();
    Ten out{};
    if (mode==0 || mode==1 || mode==7) {
        Pool sampled=middle;
        if (mode==0) {
            std::mt19937_64 random(seed);
            std::shuffle(sampled.begin(),sampled.end(),random);
        } else if (mode==1) {
            for (int i=0;i<10;++i) {
                const int a=i*n/10,b=(i+1)*n/10;
                sampled[i]=middle[a+fifth::mix(seed^i)%(b-a)];
            }
        }
        std::copy_n(sampled.begin(),10,out.begin());
        return out;
    }
    std::vector<int> pairs(n),total(n),triples(n),maximum(n),jitter(n);
    std::vector<bool> used(n);
    Mask coverage=0;
    for (int i=0;i<n;++i) jitter[i]=fifth::mix(middle[i]^seed)%100;
    for (int t=0;t<10;++t) {
        int best=-1,best_cost=0;
        for (int i=0;i<n;++i) if (!used[i]) {
            int cost=0;
            switch (mode) {
                case 2:cost=110*pairs[i]+18*total[i]+jitter[i];break;
                case 3:cost=250*maximum[i]+48*total[i]-22*count(middle[i]&~coverage)+jitter[i];break;
                case 4:cost=300*triples[i]-25*total[i]+jitter[i];break;
                case 5:cost=(t<5?130*pairs[i]+28*total[i]:0)+jitter[i];break;
                default:cost=(t%2==0?180*triples[i]+15*total[i]:16*total[i]-25*count(middle[i]&~coverage))+jitter[i];
            }
            if (best<0 || cost<best_cost) {best=i;best_cost=cost;}
        }
        used[best]=true;
        out[t]=middle[best];
        coverage|=out[t];
        for (int i=0;i<n;++i) {
            const int overlap=count(middle[i]&out[t]);
            total[i]+=overlap;
            pairs[i]+=overlap*(overlap-1)/2;
            triples[i]+=overlap*(overlap-1)*(overlap-2)/6;
            maximum[i]=std::max(maximum[i],overlap);
        }
    }
    return out;
}

void byte_counts(const Pool& pool,Mask main,Mask bonus) {
    const auto ranks=grade(pool,main,bonus);
    for (int i=1;i<=5;++i) std::cout<<ranks[i]<<' ';
}
}  // namespace review

int main() {
    using namespace review;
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
        const auto points=evidence(roots,consensus,history,focus_bank,uniform);
        const auto raws=raw_variants(roots,focus_bank,uniform,points,panels[1],seed^0x845956efULL);

        std::vector<Pool> firsts,middles;
        std::vector<broad::FinalCase> results;
        firsts.reserve(250);
        middles.reserve(1250);
        results.reserve(n);
        std::set<std::array<Mask,2>> unique;
        auto current=ids.begin();
        for (int r=0;r<variants && current!=ids.end();++r) {
            if (*current>=(r+1)*per_pool) continue;
            const Mask salt=seed^((r+1)*0xd5b2f1679ULL);
            const Orders ranks(raws[r],points,salt);
            for (int f=0;f<first_modes && current!=ids.end();++f) {
                const int first_id=r*per_pool+f*40;
                if (*current>=first_id+40) continue;
                const Mask fs=salt^((f+1)*0xa31d059ULL);
                firsts.push_back(first(ranks,panels[1].mask,f,fs));
                const auto frequency=counts(firsts.back());
                for (int m=0;m<middle_modes && current!=ids.end();++m) {
                    const int mid_id=first_id+m*final_modes;
                    if (*current>=mid_id+final_modes) continue;
                    const Mask ms=fs^((m+1)*0x2ce8282bULL);
                    middles.push_back(middle(firsts.back(),frequency,points,m,ms));
                    while (current!=ids.end() && *current<mid_id+final_modes) {
                        if (*current<mid_id) return 2;
                        const int selection=*current-mid_id;
                        const auto ten=choose(middles.back(),selection,ms^((selection+1)*0x7a6fa23ULL));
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
        byte_counts(*roots[0],main,bonus);
        byte_counts(previous_first,main,bonus);
        byte_counts(previous_mid,main,bonus);
        std::cout<<compressed::packed_grade(previous_final,main,bonus)<<' '<<compressed::packed_grade(base_uniform,main,bonus)<<'\n';
        for (const auto& raw:raws) byte_counts(raw,main,bonus);
        std::cout<<'\n';
        for (const auto& pool:firsts) byte_counts(pool,main,bonus);
        std::cout<<'\n';
        for (const auto& pool:middles) byte_counts(pool,main,bonus);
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
