#include "merge_driver.cpp"

namespace prequential {
constexpr std::array<int,5> retained_sizes{6000,8400,10200,11400,11880};
constexpr int history_size=312;
using Draws=std::array<Mask,5>;

Pool rebuild_merge(const Pool& a,const Pool& b,const std::array<const Pool*,6>& refs,
                   const third::Panel& narrow,const third::Panel& wide,Mask seed,int group,
                   int shared_pct,int left_pct,int right_pct,int bank) {
    seed^=(group+1)*0x8ad6737c51ULL;
    const merged::Pairing pair(a,b,seed);
    auto banks=merged::reservoir(pair,refs,narrow,wide,seed^0xd9d058ffULL);
    std::mt19937_64 rng(seed^((bank+1)*0xd921f6a1ULL));
    auto& donors=banks[bank];
    std::shuffle(donors.begin(),donors.end(),rng);
    Pool pool;
    pool.reserve(size);
    pool.insert(pool.end(),pair.shared.begin(),pair.shared.begin()+pair.shared.size()*shared_pct/100);
    pool.insert(pool.end(),pair.left.begin(),pair.left.begin()+pair.left.size()*left_pct/100);
    pool.insert(pool.end(),pair.right.begin(),pair.right.begin()+pair.right.size()*right_pct/100);
    const auto additions=size-pool.size();
    pool.insert(pool.end(),donors.begin(),donors.begin()+additions);
    return pool;
}

// Any ticket with at least three matches shares a triple. Union the corresponding
// historical draw bitsets so that a four-, five- or six-match draw counts once.
class HistoryIndex {
    std::vector<Draws> by_triple=std::vector<Draws>(45*45*45);
    std::array<Draws,3> period{};
public:
    explicit HistoryIndex(const Pool& history) {
        if (history.size()!=history_size) throw std::invalid_argument("expected 312 earlier draws");
        for (int t=0;t<history_size;++t) {
            const int w=t/64;
            const Mask bit=Mask{1}<<(t%64);
            period[t<52?0:t<156?1:2][w]|=bit;
            third::triples(history[t],[&](int triple){by_triple[triple][w]|=bit;});
        }
    }

    std::array<int,3> hits(Mask game) const {
        Draws draws{};
        third::triples(game,[&](int triple){
            for (int w=0;w<5;++w) draws[w]|=by_triple[triple][w];
        });
        std::array<int,3> result{};
        for (int i=0;i<3;++i) for (int w=0;w<5;++w)
            result[i]+=count(draws[w]&period[i][w]);
        return result;
    }
};

struct Suggested {
    Mask game;
    std::array<int,3> history_hits;
    int consensus;
};

std::vector<Suggested> evidence(const Pool& pool,const HistoryIndex& history,
                                  const std::array<Membership,6>& references) {
    std::vector<Suggested> result;
    result.reserve(pool.size());
    for (Mask m:pool) {
        int support=0;
        for (const auto& ref:references) support+=ref.contains(m);
        result.push_back({m,history.hits(m),support});
    }
    return result;
}

std::array<Pool,5> retained_orders(const std::vector<Suggested>& pool,Mask seed) {
    std::array<Pool,5> result;
    std::array<std::vector<double>,5> scores;
    for (const auto& row:pool) {
        const Mask m=row.game;
        const auto hit=row.history_hits;
        const double recent=hit[0], mid=hit[1]*.5, long_term=hit[2]/3.;
        scores[0].push_back(fifth::jitter(m,seed^0xd21b61ULL));
        scores[1].push_back(fifth::jitter(m,seed^0xb95d62ULL)+.34*row.consensus);
        scores[2].push_back(fifth::jitter(m,seed^0x6b8a11ULL)+.48*recent+.08*long_term);
        scores[3].push_back(fifth::jitter(m,seed^0xe7c83aULL)+.54*std::min({recent,mid,long_term})+.10*(mid+long_term));
        scores[4].push_back(fifth::jitter(m,seed^0x32921cULL)+.45*(recent-.45*mid-.55*long_term));
    }
    std::vector<int> indices(pool.size());
    for (int k=0;k<5;++k) {
        std::iota(indices.begin(),indices.end(),0);
        std::stable_sort(indices.begin(),indices.end(),[&](int a,int b){return scores[k][a]>scores[k][b];});
        result[k].reserve(pool.size());
        for (int i:indices) result[k].push_back(pool[i].game);
    }
    return result;
}

std::array<Pool,5> raw_banks(const Pool& history,const std::array<const Pool*,7>& refs,Mask seed) {
    std::array<Pool,5> banks;
    std::mt19937_64 rng(seed);
    const auto shells=fourth::panels_for(history);
    for (int route=0;route<5;++route) {
        Membership seen;
        auto& bank=banks[route];
        bank.reserve(route==4?24000:16000);
        if (route==4) {
            for (int i=0;i<size && bank.size()<24000;++i) for (const auto* p:refs) {
                const Mask m=(*p)[i];
                if (seen.add(m)) bank.push_back(m);
            }
            if (bank.size()<12000) throw std::runtime_error("reference bank too small");
            continue;
        }
        for (int attempts=0;bank.size()<16000;++attempts) {
            if (attempts==500000) throw std::runtime_error("donor bank exhausted");
            Mask m;
            if (route==0) m=fourth::uniform(rng);
            else if (route==1) {
                const Pool& anchor=*refs[bank.size()%2];
                m=fourth::mutate(anchor[fourth::index(rng,size)],1+bank.size()%3,rng);
            } else if (route==2) {
                const int window=bank.size()%3==0?52:312;
                m=shells[fourth::index(rng,window)].sample(3,rng);
            } else {
                const Mask left=history[fourth::index(rng,156)], right=history[fourth::index(rng,312)];
                if (count(left&right)>3) continue;
                m=fifth::crossover(left,right,rng);
            }
            if (seen.add(m)) bank.push_back(m);
        }
    }
    return banks;
}

std::array<Pool,2> donor_orders(const std::vector<Suggested>& bank,Mask seed) {
    std::array<Pool,2> result;
    std::array<std::vector<double>,2> scores;
    std::vector<int> indices(bank.size());
    for (const auto& row:bank) {
        const auto h=row.history_hits;
        const double forecast=.50*h[0]+.30*h[1]/2.+.20*h[2]/3.;
        scores[0].push_back(fifth::jitter(row.game,seed));
        scores[1].push_back(fifth::jitter(row.game,seed^0xd54ffe2dULL)+.7*forecast+.12*row.consensus);
    }
    for (int ranks=0;ranks<2;++ranks) {
        std::iota(indices.begin(),indices.end(),0);
        std::stable_sort(indices.begin(),indices.end(),[&](int a,int b){return scores[ranks][a]>scores[ranks][b];});
        result[ranks].reserve(bank.size());
        for (int i:indices) result[ranks].push_back(bank[i].game);
    }
    return result;
}

std::vector<Pool> variants(const Pool& source,const HistoryIndex& history,const std::array<Membership,6>& refs,
                           const std::array<std::array<Pool,2>,5>& donor_banks,Mask seed) {
    std::vector<Pool> result;
    result.reserve(250);
    for (const Pool& order:retained_orders(evidence(source,history,refs),seed)) {
        Membership kept;
        int copied=0;
        for (int retained:retained_sizes) {
            for (;copied<retained;++copied) kept.add(order[copied]);
            for (const auto& donor_bank:donor_banks) for (const Pool& bank:donor_bank) {
                Pool pool;
                pool.reserve(size);
                pool.insert(pool.end(),order.begin(),order.begin()+retained);
                for (auto m:bank) {
                    if (!kept.contains(m)) pool.push_back(m);
                    if (pool.size()==size) break;
                }
                if (pool.size()!=size) throw std::runtime_error("incomplete distinct pool");
                result.push_back(std::move(pool));
            }
        }
    }
    return result;
}
} // namespace prequential

int main() {
    using namespace prequential;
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
        Pool past(history_size);
        for (auto& m:past) m=read_mask();
        // Previous case 51 consumes the most recent 52 draws in ascending order.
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
        const std::array<const Pool*,4> early_pools{&app,&case52,&case242,&case51};
        for (int i=0;i<4;++i) for (Mask m:*early_pools[i]) earlier[i].add(m);
        fifth::Pairs recent_pairs{};
        for (Mask m:recent) fifth::each_pair(m,[&](int i){++recent_pairs[i];});
        const Pool case248=merged::rebuild248(case242,case52,case51,panels[1],earlier,recent_pairs,seed);
        const std::array<const Pool*,6> reserves{&app,&case52,&case242,&case51,&case248,&original};
        const Pool case405=rebuild_merge(case248,case52,reserves,panels[1],panels[0],seed,2,80,90,5,2);
        const Pool case749=rebuild_merge(case242,app,reserves,panels[1],panels[0],seed,3,98,50,45,4);
        const std::array<const Pool*,6> verification{&app,&case242,&case248,&case405,&case749,&case52};
        std::array<Membership,6> membership{};
        for (int i=0;i<6;++i) for (Mask m:*verification[i]) membership[i].add(m);
        const HistoryIndex history(past);
        for (int offset=0;offset<4;++offset) {
            const Mask game=case405[(draw+offset*3137)%size];
            std::array<int,3> direct{};
            for (int t=0;t<history_size;++t) if (count(past[t]&game)>=3) ++direct[t<52?0:t<156?1:2];
            if (history.hits(game)!=direct) throw std::runtime_error("historical draw lookup disagrees with direct count");
        }
        const std::array<const Pool*,7> inputs{&case405,&case749,&app,&case242,&case248,&case51,&original};
        const auto raw=raw_banks(past,inputs,seed^0x89623c87ULL);
        std::array<std::array<Pool,2>,5> banks;
        for (int i=0;i<5;++i) banks[i]=donor_orders(evidence(raw[i],history,membership),seed^((i+1)*0x239e17b31ULL));
        const std::array<const Pool*,4> starting_pools{&case405,&case749,&case242,&app};
        std::array<std::vector<Pool>,4> variants_by_source;
        std::set<std::array<Mask,2>> distinct;
        for (int i=0;i<4;++i) {
            variants_by_source[i]=variants(*starting_pools[i],history,membership,banks,seed^((i+1)*0x5d1e35dbULL));
            for (const Pool& p:variants_by_source[i]) distinct.insert(fifth::key(p));
        }
        if (distinct.size()!=1000) throw std::runtime_error("identical unordered case pools");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:verification) std::cout<<hash(*p)<<'\n';
        for (const auto& group:variants_by_source) for (const Pool& p:group) std::cout<<hash(p)<<'\n';
        std::cout.flush();
        int official;
        if (!(std::cin>>official) || official!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:verification) emit(grade(*p,main,bonus));
        int i=0;
        for (const auto& group:variants_by_source) for (const Pool& p:group) {
            emit(grade(p,main,bonus));
            if (rep<2 && (37*i+17+rep*23)%250==draw-1001) {
                for (Mask m:p) std::cout<<m<<' ';
                std::cout<<'\n';
            }
            ++i;
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
