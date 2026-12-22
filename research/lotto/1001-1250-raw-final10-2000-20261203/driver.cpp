#include <queue>
#include "prequential_driver.cpp"

namespace final20 {
using Roots=std::array<const Pool*,4>;
constexpr int experiments=2000;
constexpr int shortlist_size=64;
constexpr std::array<int,5> keep_sizes{7800,9600,10800,11520,11880};

Pool rebuild_case(const Pool& source,const prequential::HistoryIndex& history,const std::array<Membership,6>& refs,
                  const Pool& donors,Mask seed,int retain_mode) {
    const auto orders=prequential::retained_orders(prequential::evidence(source,history,refs),seed);
    Pool pool(orders[retain_mode].begin(),orders[retain_mode].begin()+10200);
    Membership kept;
    for (Mask m:pool) kept.add(m);
    for (Mask m:donors) {
        if (!kept.contains(m)) pool.push_back(m);
        if (pool.size()==size) return pool;
    }
    throw std::runtime_error("reference descendant pool exhausted");
}

struct Game {
    Mask m;
    std::array<double,5> retention;
    std::array<double,4> donor_order;
    std::array<double,4> pick_order;
};

std::vector<Game> score(const Pool& pool,const prequential::HistoryIndex& history,
                        const std::array<Membership,6>& refs,Mask narrow,Mask seed) {
    std::vector<Game> scores;
    scores.reserve(pool.size());
    for (Mask m:pool) {
        const auto h=history.hits(m);
        const double recent=h[0], middle=h[1]*.5, long_term=h[2]/3.;
        const double prior=.43*recent+.33*middle+.24*long_term;
        const double stable=std::min({recent,middle,long_term});
        const double strata=std::abs(count(m&narrow)-2);
        int consensus=0;
        for (const auto& ref:refs) consensus+=ref.contains(m);
        auto j=[&](Mask x){return fifth::jitter(m,seed^x);};
        scores.push_back({m,
            {j(0x12431a5ULL),j(0x99b08a5ULL)+.45*consensus,j(0xc2083ULL)+.58*stable+.10*long_term,
             j(0x9f364cULL)+.3*prior-.13*strata,j(0x2bd0b1ULL)-.35*(recent-middle-long_term*.02)},
            {j(0x633f4eULL),j(0x25b7ceULL)+.58*prior,j(0xbac1a2ULL)+.45*consensus+.18*middle,
             j(0x10dcbaULL)+.6*stable+.10*long_term-.15*strata},
            {j(0x40fe39ULL),j(0x3926a3ULL)+.58*prior,j(0x4bb38eULL)+.45*consensus+.28*middle,
             j(0x1a60e7ULL)+.51*stable+.18*long_term-.12*strata}});
    }
    return scores;
}

struct Rank {
    int policy;
    bool operator()(const Game* a,const Game* b) const {
        const double x=a->pick_order[policy],y=b->pick_order[policy];
        return x==y ? a->m<b->m : x>y;
    }
};

class Shortlist {
    std::priority_queue<const Game*,std::vector<const Game*>,Rank> heap;
    Rank ranking;
public:
    explicit Shortlist(int policy) : heap(Rank{policy}),ranking{policy} {}
    void consider(const Game* game) {
        if (heap.size()==shortlist_size) {
            if (!ranking(game,heap.top())) return;
            heap.pop();
        }
        heap.push(game);
    }
    Pool final(int policy) {
        Pool ordered;
        while (!heap.empty()) {ordered.push_back(heap.top()->m);heap.pop();}
        std::reverse(ordered.begin(),ordered.end());
        if (ordered.size()<10) throw std::runtime_error("insufficient final shortlist");
        if (policy==0) return Pool(ordered.begin(),ordered.begin()+10);
        std::array<int,shortlist_size> max_overlap{},sum_overlap{},repeated_pairs{},repeated_triples{};
        std::array<bool,shortlist_size> chosen{};
        Pool result;
        for (int slot=0;slot<10;++slot) {
            auto priority=[&](int i) -> std::array<int,4> {
                if (policy==1) return {max_overlap[i],sum_overlap[i],i,0};
                if (policy==2) return {repeated_pairs[i],max_overlap[i],sum_overlap[i],i};
                return {repeated_triples[i],sum_overlap[i],max_overlap[i],i};
            };
            int best=-1;
            for (int i=0;i<static_cast<int>(ordered.size());++i)
                if (!chosen[i] && (best<0 || priority(i)<priority(best))) best=i;
            const Mask m=ordered[best];
            chosen[best]=true;
            result.push_back(m);
            for (int i=0;i<static_cast<int>(ordered.size());++i) {
                const int n=count(m&ordered[i]);
                max_overlap[i]=std::max(n,max_overlap[i]);
                sum_overlap[i]+=n;
                repeated_pairs[i]+=n*(n-1)/2;
                repeated_triples[i]+=n*(n-1)*(n-2)/6;
            }
        }
        return result;
    }
};

using BankViews=std::array<std::array<std::vector<const Game*>,4>,5>;

std::array<Pool,5> make_banks(const Roots& roots,const Pool& recent,const std::array<const Pool*,8>& references,
                             const third::Panel& narrow,const third::Panel& wide,Mask seed) {
    std::array<Pool,5> result;
    std::mt19937_64 rng(seed);
    for (int method=0;method<5;++method) {
        auto& bank=result[method];
        Membership existing;
        if (method==3) {
            for (int i=0;i<size && bank.size()<25000;++i) for (auto pool:references) {
                const Mask m=(*pool)[i];
                if (existing.add(m)) bank.push_back(m);
            }
            continue;
        }
        for (int attempts=0;bank.size()<17000;++attempts) {
            if (attempts==600000) throw std::runtime_error("insufficient donor bank");
            Mask m;
            switch (method) {
                case 0: m=fourth::uniform(rng);break;
                case 1: {
                    const Pool& source=*roots[bank.size()%2];
                    m=fourth::mutate(source[fourth::index(rng,size)],1+bank.size()%2,rng);
                    break;
                }
                case 2: {
                    const auto& root=*roots[bank.size()%4];
                    const Mask historical=recent[fourth::index(rng,52)];
                    const Mask anchor=root[fourth::index(rng,size)];
                    if (count(historical&anchor)>3) continue;
                    m=fifth::crossover(historical,anchor,rng);
                    break;
                }
                default: {
                    const int type=bank.size()%4;
                    m=type<2 ? narrow.sample(type==0?2:4,rng) : wide.sample(type==2?2:5,rng);
                }
            }
            if (existing.add(m)) bank.push_back(m);
        }
    }
    return result;
}

struct CandidatePool {Pool raw,selected;};

std::array<Pool,4> reference_final(const std::vector<Game>& source) {
    std::array<Pool,4> result;
    for (int method=0;method<4;++method) {
        Shortlist ranking(method);
        for (const auto& g:source) ranking.consider(&g);
        result[method]=ranking.final(method);
    }
    return result;
}

std::vector<CandidatePool> generate(const std::vector<Game>& root,const BankViews& banks) {
    std::vector<CandidatePool> result;
    result.reserve(500);
    std::vector<const Game*> ordered;
    ordered.reserve(size);
    for (const auto& g:root) ordered.push_back(&g);
    for (int mode=0;mode<5;++mode) {
        std::stable_sort(ordered.begin(),ordered.end(),[&](const Game* a,const Game* b) {
            return a->retention[mode]==b->retention[mode] ? a->m<b->m : a->retention[mode]>b->retention[mode];
        });
        Membership kept;
        Pool held;
        held.reserve(size);
        std::array<Shortlist,4> rankings{Shortlist(0),Shortlist(1),Shortlist(2),Shortlist(3)};
        int filled=0;
        for (int target:keep_sizes) {
            for (;filled<target;++filled) {
                const auto* game=ordered[filled];
                held.push_back(game->m);
                kept.add(game->m);
                for (auto& rank:rankings) rank.consider(game);
            }
            for (const auto& bank:banks) for (int policy=0;policy<4;++policy) {
                Pool raw;
                raw.reserve(size);
                raw.insert(raw.end(),held.begin(),held.end());
                auto shortlist=rankings[policy];
                for (auto g:bank[policy]) {
                    if (!kept.contains(g->m)) {
                        raw.push_back(g->m);
                        shortlist.consider(g);
                    }
                    if (raw.size()==size) break;
                }
                if (raw.size()!=size) throw std::runtime_error("pool short of 12000 games");
                result.push_back({std::move(raw),shortlist.final(policy)});
            }
        }
    }
    return result;
}
} // namespace final20

int main() {
    using namespace final20;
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
        fifth::Pairs recent_pairs{};
        for (Mask m:recent) fifth::each_pair(m,[&](int i){++recent_pairs[i];});
        const Pool case248=merged::rebuild248(case242,case52,case51,panels[1],earlier,recent_pairs,seed);
        const std::array<const Pool*,6> reserves{&app,&case52,&case242,&case51,&case248,&original};
        const Pool case405=prequential::rebuild_merge(case248,case52,reserves,panels[1],panels[0],seed,2,80,90,5,2);
        const Pool case749=prequential::rebuild_merge(case242,app,reserves,panels[1],panels[0],seed,3,98,50,45,4);
        const std::array<const Pool*,6> verification{&app,&case242,&case248,&case405,&case749,&case52};
        std::array<Membership,6> refs{};
        for (int i=0;i<6;++i) for (Mask m:*verification[i]) refs[i].add(m);
        const prequential::HistoryIndex history(past);
        const std::array<const Pool*,7> past_banks{&case405,&case749,&app,&case242,&case248,&case51,&original};
        const auto prior_raw=prequential::raw_banks(past,past_banks,seed^0x89623c87ULL);
        const Pool shared_bank=prequential::donor_orders(prequential::evidence(prior_raw[4],history,refs),
            seed^(5*0x239e17b31ULL))[1];
        const Pool case230=rebuild_case(case405,history,refs,shared_bank,seed^0x5d1e35dbULL,4);
        const Pool case880=rebuild_case(app,history,refs,shared_bank,seed^(4*0x5d1e35dbULL),2);
        const Roots roots{&case405,&case230,&case880,&app};
        const std::array<const Pool*,8> donor_refs{&case405,&case230,&case880,&app,&case242,&case248,&case51,&original};
        auto raw_banks=make_banks(roots,recent,donor_refs,panels[1],panels[0],seed^0x23af0936ULL);
        const Mask score_seed=seed^0x9971cdd221ULL;
        std::array<std::vector<Game>,5> scored_banks;
        BankViews bank_views;
        for (int b=0;b<5;++b) {
            auto& scored=scored_banks[b];
            scored=score(raw_banks[b],history,refs,panels[1].mask,score_seed);
            for (int p=0;p<4;++p) {
                auto& view=bank_views[b][p];
                view.reserve(scored.size());
                for (const auto& g:scored) view.push_back(&g);
                std::stable_sort(view.begin(),view.end(),[p](const Game* a,const Game* b){
                    return a->donor_order[p]==b->donor_order[p] ? a->m<b->m : a->donor_order[p]>b->donor_order[p];
                });
            }
        }
        std::array<std::vector<CandidatePool>,4> all;
        std::array<std::array<Pool,4>,4> controls;
        std::set<std::array<Mask,2>> unique;
        for (int i=0;i<4;++i) {
            const auto scored=score(*roots[i],history,refs,panels[1].mask,score_seed);
            controls[i]=reference_final(scored);
            all[i]=generate(scored,bank_views);
            for (const auto& p:all[i]) unique.insert(fifth::key(p.raw));
        }
        if (unique.size()!=experiments) throw std::runtime_error("identical unordered raw pools");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:roots) std::cout<<hash(*p)<<'\n';
        for (const auto& row:controls) for (const auto& games:row) std::cout<<hash(games)<<'\n';
        for (const auto& group:all) for (const auto& c:group) std::cout<<hash(c.raw)<<' '<<hash(c.selected)<<'\n';
        std::cout.flush();
        int official;
        if (!(std::cin>>official) || official!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:roots) emit(grade(*p,main,bonus));
        for (const auto& row:controls) for (const auto& games:row) emit(grade(games,main,bonus));
        int i=0;
        for (const auto& group:all) for (const auto& c:group) {
            const auto grades=grade(c.selected,main,bonus);
            emit(grade(c.raw,main,bonus));
            emit(grades);
            const bool audit=(i%3==rep && (37*i+17+rep*23)%250==draw-1001);
            if (audit || grades[1]+grades[2]+grades[3]>0) {
                for (Mask m:c.selected) std::cout<<m<<' ';
                std::cout<<'\n';
            }
            if (audit) {
                for (Mask m:c.raw) std::cout<<m<<' ';
                std::cout<<'\n';
            }
            ++i;
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
