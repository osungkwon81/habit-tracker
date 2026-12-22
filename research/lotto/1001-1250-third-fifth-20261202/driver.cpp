#define main previous_driver_main
#include "second_driver.cpp"
#undef main

namespace third {
constexpr std::array<int,5> keeps{3600,5400,7200,9000,10200};
constexpr int fair_per_stratum = 24;
constexpr int conditional_probes = 32;
constexpr int probe_count = 7 * fair_per_stratum + conditional_probes;

struct Panel {
    Mask mask;
    std::vector<Mask> inside, outside;
    std::array<int,7> capacity{};
    std::array<std::array<float,7>,7> probability{};
    explicit Panel(Mask m) : mask(m) {
        for (int bit=0;bit<45;++bit) {
            Mask b=Mask{1}<<bit;
            (m&b ? inside : outside).push_back(b);
        }
        const int width=inside.size(), outer=45-width;
        const auto c=rb::detail::choose;
        for (int h=0;h<=6;++h) {
            capacity[h]=c(width,h)*c(outer,6-h);
            for (int k=0;k<=6;++k) {
                int64_t ways=0;
                for (int x=0;x<=3;++x)
                    ways+=int64_t{c(k,x)}*c(width-k,h-x)*c(6-k,3-x)*c(outer-6+k,3-h+x);
                probability[h][k]=static_cast<float>(ways)/capacity[h];
            }
        }
    }
    Mask sample(int h,std::mt19937_64& rng) const {
        Mask m=0;
        while (count(m)<h) m|=inside[finalsource::detail::uniform_index(rng,inside.size())];
        while (count(m)<6) m|=outside[finalsource::detail::uniform_index(rng,outside.size())];
        return m;
    }
};

struct Probes {
    std::array<Mask,probe_count> masks{};
    std::array<float,probe_count> fair{}, conditional{};
    Probes(const Panel& focus,const Pool& baseline,Mask seed) {
        std::mt19937_64 rng(seed^0x607de9118abeULL);
        int i=0;
        Membership used;
        for (int k=0;k<=6;++k) for (int j=0;j<fair_per_stratum;++j) {
            Mask m;
            do {m=focus.sample(k,rng);} while (!used.add(m));
            masks[i]=m;
            fair[i++]=static_cast<float>(focus.capacity[k])/(8145060.f*fair_per_stratum);
        }
        for (;i<probe_count;++i) {
            Mask m;
            do {m=baseline[finalsource::detail::uniform_index(rng,size)];} while (!used.add(m));
            masks[i]=m;
            conditional[i]=1.f/conditional_probes;
        }
    }
};

template<class Action>
void triples(Mask m,Action operation) {
    std::array<int,6> balls{};
    for (auto& ball:balls) {ball=__builtin_ctzll(m);m&=m-1;}
    for (int i=0;i<4;++i) for (int j=i+1;j<5;++j) for (int k=j+1;k<6;++k)
        operation((balls[i]*45+balls[j])*45+balls[k]);
}

std::array<Pool,4> retention_orders(const Pool& baseline,Mask old_focus,Mask other_focus,Mask seed) {
    Pool blind=baseline;
    std::mt19937_64 rng(seed^0xf593bb9df23ac17ULL);
    std::shuffle(blind.begin(),blind.end(),rng);
    std::vector<int> triple_count(45*45*45);
    for (auto m:baseline) triples(m,[&](int k){++triple_count[k];});
    std::vector<std::array<double,3>> scores;
    scores.reserve(size);
    // Source order is meaningful: the first 4800 candidates descend from the earlier hedge.
    for (int i=0;i<size;++i) {
        const Mask m=baseline[i];
        const double jitter=std::generate_canonical<double,53>(rng);
        double rarity=0.;
        triples(m,[&](int k){rarity+=1./triple_count[k];});
        scores.push_back({jitter+0.6*(i<4800),jitter+0.17*count(m&other_focus)-0.06*count(m&old_focus),
                          jitter+2.5*rarity});
    }
    std::array<Pool,4> result;
    result[0]=std::move(blind);
    std::vector<int> indices(size);
    for (int mode=1;mode<4;++mode) {
        std::iota(indices.begin(),indices.end(),0);
        std::stable_sort(indices.begin(),indices.end(),[&](int a,int b){return scores[a][mode-1]>scores[b][mode-1];});
        auto& order=result[mode];
        order.reserve(size);
        for (int i:indices) order.push_back(baseline[i]);
    }
    return result;
}

using Expected = std::array<float,probe_count>;
using ExpectedTable = std::array<std::array<Expected,7>,7>;
using Strata = std::array<std::array<int,7>,7>;

struct Component {int panel=0,h=0,n=0;};
using Mix = std::array<Component,3>;
struct Policy {
    std::array<int,3> panels;
    std::array<int,3> shares;
    float band, above, low, joint;
};
constexpr std::array<Policy,10> policies{{
    {{0,0,0},{0,0,0},1.f,.10f,.12f,0.f},
    {{1,1,0},{0,0,0},1.f,.15f,.12f,0.f},
    {{2,2,0},{0,0,0},1.f,.15f,.12f,0.f},
    {{3,3,0},{0,0,0},1.f,.15f,.12f,0.f},
    {{4,4,0},{0,0,0},1.f,.15f,.12f,0.f},
    {{0,6,0},{3,2,0},1.f,.10f,.12f,0.f},
    {{0,6,0},{4,1,0},.25f,1.f,.12f,.10f},
    {{0,5,0},{3,2,0},1.f,.35f,.55f,0.f},
    {{0,5,6},{3,1,1},.70f,.10f,.12f,.55f},
    {{0,6,4},{3,1,1},.25f,1.f,.40f,.35f}
}};

Mix choose(const Policy& policy,int donor_size,const Expected& kept,
           const ExpectedTable& rates,const Probes& probes,const Strata& available) {
    Mix best{};
    double highest=-1.e50;
    auto consider=[&](int a,int b,int c,int first,int second,int third) {
        // Donors from a different panel can collide with this component. Reserve space even
        // if every donor from the other panels were to use the same stratum.
        const bool mixed = policy.panels[0] != policy.panels[1];
        const int minimum=mixed?donor_size:0;
        if (available[policy.panels[0]][a]<std::max(first,minimum) ||
            available[policy.panels[1]][b]<std::max(second,minimum) ||
            (third && available[policy.panels[2]][c]<donor_size)) return;
        const auto& r1=rates[policy.panels[0]][a];
        const auto& r2=rates[policy.panels[1]][b];
        const auto& r3=rates[policy.panels[2]][c];
        double value=0.;
        for (int i=0;i<probe_count;++i) {
            const float x=kept[i]+first*r1[i]+second*r2[i]+third*r3[i];
            const float above=std::clamp((x-380.f)/40.f,0.f,1.f);
            const float band=above*std::clamp((520.f-x)/40.f,0.f,1.f);
            const float low=std::clamp((220.f-x)/40.f,0.f,1.f);
            value+=probes.fair[i]*(policy.band*band+policy.above*above-policy.low*low)
                   +policy.joint*probes.conditional[i]*(.6f*band+.4f*above);
        }
        if (value>highest) {
            highest=value;
            best={{{policy.panels[0],a,first},{policy.panels[1],b,second},{policy.panels[2],c,third}}};
        }
    };
    if (!policy.shares[0]) {
        // At least 10% from each of two strata. Neither stratum comes from the target draw.
        for (int a=0;a<6;++a) for (int b=a+1;b<=6;++b) for (int weight=1;weight<=9;++weight) {
            const int n=donor_size*weight/10;
            consider(a,b,0,n,donor_size-n,0);
        }
    } else {
        const int first=donor_size*policy.shares[0]/5;
        const int second=donor_size*policy.shares[1]/5;
        const int third=donor_size-first-second;
        for (int a=0;a<=6;++a) for (int b=0;b<=6;++b)
            for (int c=0;c<=(third?6:0);++c) consider(a,b,c,first,second,third);
    }
    if (highest==-1.e50) throw std::runtime_error("no feasible grouping of donors");
    return best;
}

Case generate_case(const Pool& retained,const Membership& retained_members,const Membership& baseline,
                   const std::vector<Panel>& panels,const Mix& mix,Mask seed) {
    Case result{retained,{},static_cast<int>(retained.size()),static_cast<int>(retained.size())};
    result.pool.reserve(size);
    auto seen=retained_members;
    for (const auto c:mix) {
        std::mt19937_64 random(seed ^ (panels[c.panel].mask*0x4d126fa1b5ULL) ^ ((c.h+1)*0x9e3779b97f4a7c15ULL));
        const auto& panel=panels[c.panel];
        int new_count=0;
        for (int attempts=0;new_count<c.n;++attempts) {
            if (attempts==3000000) throw std::runtime_error("donor stratum exhausted");
            const Mask m=panel.sample(c.h,random);
            if (!seen.add(m)) continue;
            result.pool.push_back(m);
            result.overlap+=baseline.contains(m);
            ++new_count;
        }
    }
    return result;
}

Case case51(const Pool& baseline,Mask focus,const Pool& recent,Mask seed) {
    Pool shuffled=baseline;
    std::mt19937_64 perm(seed^0x93f82a16b1ULL);
    std::shuffle(shuffled.begin(),shuffled.end(),perm);
    Pool retained(shuffled.begin(),shuffled.begin()+9000);
    ::Mix prior_counts{},recent_counts{},kept{};
    Membership prior_members,retained_members;
    for (auto m:baseline) {prior_members.add(m);++prior_counts[count(m&focus)];}
    for (auto m:recent) ++recent_counts[count(m&focus)];
    for (auto m:retained) {retained_members.add(m);++kept[count(m&focus)];}
    const auto f=::mixes(kept,prior_counts,recent_counts,9000)[0];
    return ::generate(retained,retained_members,prior_members,focus,seed^(focus*0x2409b173ULL),f.units);
}
} // namespace third

int main() {
    using namespace third;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw,rep;
    Mask seed;
    while (std::cin>>draw>>rep>>seed) {
        std::vector<third::Panel> panels;
        for (int width:{15,12,18,21,24,15,15}) {
            Mask panel;
            if (!(std::cin>>panel) || panel>>45 || count(panel)!=width) return 2;
            panels.emplace_back(panel);
        }
        Pool recent(52);
        for (auto& m:recent) m=read_mask();
        namespace ref = finalsource::detail;
        const ref::Panel focus(panels[0].mask);
        ref::Rng rand(seed^0x734aae29ULL^0x5e777fb9c330f1b7ULL);
        auto orig=ref::unique_by_slot([&](int slot){return ref::ticket(focus,slot%2==0?2:5,rand);});
        Pool baseline=yesterday(panels[0].mask,seed^0x1d5ce8b77ULL,orig);
        Case past=case51(baseline,panels[6].mask,recent,seed);
        Probes probes(panels[0],baseline,seed);
        ExpectedTable rates{};
        for (int panel=0;panel<7;++panel) for (int h=0;h<=6;++h) for (int i=0;i<probe_count;++i)
            rates[panel][h][i]=panels[panel].probability[h][count(panels[panel].mask&probes.masks[i])];
        Membership base;
        for (Mask m:baseline) base.add(m);
        std::vector<Case> cases;
        cases.reserve(200);
        std::vector<third::Mix> designs;
        designs.reserve(200);
        for (const Pool& order:retention_orders(baseline,panels[0].mask,panels[6].mask,seed)) {
            Expected observed{};
            Membership retained_members;
            Strata available;
            for (int p=0;p<7;++p) available[p]=panels[p].capacity;
            int done=0;
            for (int kept:keeps) {
                for (;done<kept;++done) {
                    Mask m=order[done];
                    retained_members.add(m);
                    for (int p=0;p<7;++p) --available[p][count(m&panels[p].mask)];
                    for (int i=0;i<probe_count;++i) observed[i]+=count(m&probes.masks[i])==3;
                }
                Pool retained(order.begin(),order.begin()+kept);
                for (const auto& p:policies) {
                    auto design=choose(p,size-kept,observed,rates,probes,available);
                    cases.push_back(generate_case(retained,retained_members,base,panels,design,seed));
                    designs.push_back(design);
                }
            }
        }
        std::cout<<"READY "<<draw<<' '<<rep<<'\n'<<hash(orig)<<'\n'<<hash(baseline)<<'\n'<<hash(past.pool)<<'\n';
        for (std::size_t i=0;i<cases.size();++i) {
            std::cout<<hash(cases[i].pool)<<' '<<cases[i].overlap;
            for (auto c : designs[i]) std::cout<<' '<<c.panel<<' '<<c.h<<' '<<c.n;
            std::cout<<'\n';
        }
        std::cout.flush();
        int verified;
        if (!(std::cin>>verified) || verified!=draw) return 2;
        Mask main=read_mask(),bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        emit(grade(orig,main,bonus));
        emit(grade(baseline,main,bonus));
        emit(grade(past.pool,main,bonus));
        for (int i=0;i<200;++i) {
            emit(grade(cases[i].pool,main,bonus));
            if ((37*i+17+rep*23)%250==draw-1001) {
                for (Mask m:cases[i].pool) std::cout<<m<<' ';
                std::cout<<'\n';
            }
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
