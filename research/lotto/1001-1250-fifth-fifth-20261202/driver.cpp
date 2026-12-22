#include <set>
#include "fourth_driver.cpp"

namespace fifth {
constexpr std::array<int,5> kept_sizes{9600,10800,11400,11700,11880};
constexpr int fair_probes=42, all_probes=64;
using Pairs=std::array<int,45*45>;
using Observed=std::array<int,all_probes>;

Mask mix(Mask x) {
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL;
    return x^(x>>31);
}

double jitter(Mask m,Mask seed) {
    return (mix(m^seed)>>11)*0x1.0p-53;
}

template<class F>
void each_pair(Mask m,F use) {
    for (Mask a=m;a;a&=a-1) {
        int x=__builtin_ctzll(a);
        for (Mask b=a&(a-1);b;b&=b-1) use(x*45+__builtin_ctzll(b));
    }
}

Pool ref242(const Pool& ref52,const Pool& app,Mask seed) {
    Pool kept=ref52;
    const Mask variant_seed=seed^0x45b02d199ULL;
    std::mt19937_64 rng(variant_seed^0x2dd9a37f49ULL);
    std::shuffle(kept.begin(),kept.end(),rng);
    kept.resize(11640);
    Membership membership;
    for (Mask m:kept) membership.add(m);
    return fourth::fill(kept,membership,app,{},{},1,variant_seed);
}

struct Probes {
    std::array<Mask,all_probes> masks{};
    Probes(const third::Panel& narrow,const Pool& source,Mask seed) {
        std::mt19937_64 rng(seed^0x116d550eULL);
        Membership seen;
        for (int i=0;i<all_probes;++i) {
            Mask m;
            do {
                m=i<fair_probes ? narrow.sample(i/6,rng) : source[fourth::index(rng,size)];
            } while (!seen.add(m));
            masks[i]=m;
        }
    }
    Mask matches(Mask m) const {
        Mask bits=0;
        for (int i=0;i<all_probes;++i) bits|=static_cast<Mask>(count(m&masks[i])==3)<<i;
        return bits;
    }
};

struct Donor {
    Mask ticket,hits;
    double random, consensus, recent_pair_score;
};

std::vector<Donor> bank(Pool pool,const Probes& probes,const std::array<Membership,4>& refs,
                        const Pairs& recent,Mask seed) {
    std::mt19937_64 rng(seed);
    std::shuffle(pool.begin(),pool.end(),rng);
    std::vector<Donor> values;
    values.reserve(pool.size());
    for (Mask m:pool) {
        int support=0, hot=0;
        for (const auto& ref:refs) support+=ref.contains(m);
        each_pair(m,[&](int i){hot+=recent[i];});
        values.push_back({m,probes.matches(m),jitter(m,seed),static_cast<double>(support),hot/15.});
    }
    return values;
}

Mask crossover(Mask local,Mask other,std::mt19937_64& rng) {
    Mask m=local;
    while (count(m)>3) m&=~(Mask{1}<<fourth::index(rng,45));
    // Keep exactly three source numbers from each anchor when they are compatible.
    Mask eligible=other&~local;
    if (count(eligible)<3) return fourth::mutate(local,2,rng);
    while (count(eligible)>3) eligible&=~(Mask{1}<<fourth::index(rng,45));
    return m|eligible;
}

std::array<Pool,4> retention_orders(const Pool& source,const Membership& app,const Membership& sibling,
                                    const Pairs& recent,Mask seed) {
    std::array<Pool,4> orders;
    std::vector<std::array<double,4>> scores;
    scores.reserve(size);
    for (Mask m:source) {
        const double noise=jitter(m,seed);
        int hot=0;
        each_pair(m,[&](int i){hot+=recent[i];});
        scores.push_back({noise,jitter(m,seed^0x2a973b14ULL)+0.55*sibling.contains(m),
            jitter(m,seed^0x498f17b2ULL)+0.7*app.contains(m),jitter(m,seed^0x5bca1e9ULL)+0.28*hot/15.});
    }
    std::vector<int> order(size);
    for (int mode=0;mode<4;++mode) {
        std::iota(order.begin(),order.end(),0);
        std::stable_sort(order.begin(),order.end(),[&](auto a,auto b){return scores[a][mode]>scores[b][mode];});
        orders[mode].reserve(size);
        for (int i:order) orders[mode].push_back(source[i]);
    }
    return orders;
}

struct Candidate {
    const Donor* donor;
    std::array<double,5> scores;
};

std::vector<Candidate> rate(const std::vector<Donor>& bank,const Membership& retained,const Pairs& pairs,
                            const Observed& counts,int additions,Mask seed) {
    Mask near=0, too_high=0, conditional_near=0;
    const float estimated_other=additions*(20.f*9139)/8145060;
    for (int i=0;i<all_probes;++i) {
        const float projected=counts[i]+estimated_other;
        if (projected>=335 && projected<=470) near|=Mask{1}<<i;
        if (projected>=495) too_high|=Mask{1}<<i;
        if (i>=fair_probes && projected>=355 && projected<=470) conditional_near|=Mask{1}<<i;
    }
    std::vector<Candidate> choices;
    choices.reserve(2*additions+500);
    for (const Donor& d:bank) {
        if (retained.contains(d.ticket)) continue;
        double rarity=0;
        each_pair(d.ticket,[&](int i){rarity+=60./(60.+pairs[i]);});
        const double band=.09*count(d.hits&near)-.075*count(d.hits&too_high);
        const double condition=.10*count(d.hits&conditional_near);
        choices.push_back({&d,{d.random,
            jitter(d.ticket,seed^0xb3f421ULL)+.25*d.consensus,
            jitter(d.ticket,seed^0x92bc5aULL)+band,
            jitter(d.ticket,seed^0xe21af9ULL)+.9*rarity/15.,
            jitter(d.ticket,seed^0xef9291ULL)+band+condition+.12*d.consensus+.04*d.recent_pair_score}});
        if (static_cast<int>(choices.size())==2*additions+500) break;
    }
    if (static_cast<int>(choices.size())<additions) throw std::runtime_error("candidate bank too small");
    return choices;
}

std::vector<Pool> generate_variants(const Pool& source,const Pool& sibling,const Pool& app,const Pool& old,
                                    const Pool& ref51,const Pool& recent,const third::Panel& narrow,
                                    const std::array<Membership,4>& references,const Pairs& recent_pairs,Mask seed) {
    const Probes probes(narrow,source,seed);
    const auto shells=fourth::panels_for(recent);
    std::array<Pool,4> raw;
    Membership common;
    for (const Pool* input:{&app,&old}) for (Mask m:*input) if (common.add(m)) raw[0].push_back(m);
    raw[1]=ref51;
    std::mt19937_64 rng(seed^0xa42f87b53ULL);
    for (int i=2;i<=3;++i) {
        Membership seen;
        while (raw[i].size()<12000) {
            Mask m;
            if (i==2) m=crossover(source[fourth::index(rng,size)],app[fourth::index(rng,size)],rng);
            else m=raw[i].size()%2==0 ? fourth::uniform(rng) : shells[fourth::index(rng,shells.size())].sample(3,rng);
            if (seen.add(m)) raw[i].push_back(m);
        }
    }
    std::array<std::vector<Donor>,4> banks;
    for (int j=0;j<4;++j) banks[j]=bank(std::move(raw[j]),probes,references,recent_pairs,seed^((j+1)*0x3bb69b223ULL));

    Membership sibling_members;
    for (Mask m:sibling) sibling_members.add(m);
    std::vector<Pool> result;
    result.reserve(400);
    for (const auto& order:retention_orders(source,references[0],sibling_members,recent_pairs,seed)) {
        int copied=0;
        Membership retained;
        Observed counts{};
        Pairs pairs{};
        for (int keep:kept_sizes) {
            for (;copied<keep;++copied) {
                Mask m=order[copied];
                retained.add(m);
                each_pair(m,[&](int i){++pairs[i];});
                Mask bits=probes.matches(m);
                while (bits) {
                    ++counts[__builtin_ctzll(bits)];
                    bits&=bits-1;
                }
            }
            const int additions=size-keep;
            for (const auto& b:banks) {
                auto candidates=rate(b,retained,pairs,counts,additions,seed);
                for (int method=0;method<5;++method) {
                    auto rank=[&](const Candidate& a,const Candidate& b){
                        double x=a.scores[method],y=b.scores[method];
                        return x==y ? a.donor->ticket<b.donor->ticket : x>y;
                    };
                    std::partial_sort(candidates.begin(),candidates.begin()+additions,candidates.end(),rank);
                    Pool pool;
                    pool.reserve(size);
                    pool.insert(pool.end(),order.begin(),order.begin()+keep);
                    for (int i=0;i<additions;++i) pool.push_back(candidates[i].donor->ticket);
                    result.push_back(std::move(pool));
                }
            }
        }
    }
    return result;
}

std::array<Mask,2> key(const Pool& pool) {
    // Independent, order-insensitive accumulators audit distinct ticket sets, not just distinct orders.
    std::array<Mask,2> stamp{};
    for (auto m:pool) {stamp[0]^=mix(m^0x3d5cbc671ULL);stamp[1]+=mix(m^0x1b1577d3ULL);}
    return stamp;
}
} // namespace fifth

int main() {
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
        Pool recent(52);
        for (auto& m:recent) m=read_mask();
        namespace ref = finalsource::detail;
        const ref::Panel focus(panels[0].mask);
        ref::Rng random(seed^0x734aae29ULL^0x5e777fb9c330f1b7ULL);
        const Pool original=ref::unique_by_slot([&](int slot){return ref::ticket(focus,slot%2==0?2:5,random);});
        const Pool app=yesterday(panels[0].mask,seed^0x1d5ce8b77ULL,original);
        const Pool case52=fourth::rebuild52(app,panels,seed);
        const Pool case242=fifth::ref242(case52,app,seed);
        const Pool case51=third::case51(app,panels[6].mask,recent,seed).pool;
        const std::array<const Pool*,4> reference_pools{&app,&case52,&case242,&case51};
        std::array<Membership,4> refs;
        for (int i=0;i<4;++i) for (Mask m:*reference_pools[i]) refs[i].add(m);
        fifth::Pairs pairs{};
        for (Mask m:recent) fifth::each_pair(m,[&](int i){++pairs[i];});
        const auto from242=fifth::generate_variants(case242,case52,app,original,case51,recent,panels[1],refs,pairs,seed^0x6e4217bdULL);
        const auto from52=fifth::generate_variants(case52,case242,app,original,case51,recent,panels[1],refs,pairs,seed^0xaefd254ffULL);
        std::array<const std::vector<Pool>*,2> all{&from242,&from52};
        std::set<std::array<Mask,2>> distinct;
        for (auto group:all) for (const auto& pool:*group) distinct.insert(fifth::key(pool));
        if (distinct.size()!=800) throw std::runtime_error("two variants contain the same unordered set of tickets");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:reference_pools) std::cout<<hash(*p)<<'\n';
        for (auto group:all) for (const auto& pool:*group) std::cout<<hash(pool)<<'\n';
        std::cout.flush();
        int verified;
        if (!(std::cin>>verified) || verified!=draw) return 2;
        Mask main=read_mask(),bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:reference_pools) emit(grade(*p,main,bonus));
        int i=0;
        for (auto group:all) for (const auto& pool:*group) {
            emit(grade(pool,main,bonus));
            // Two seeds audit separately chosen complete materializations for each policy.
            if (rep<2 && (37*i+17+rep*23)%250==draw-1001) {
                for (Mask m:pool) std::cout<<m<<' ';
                std::cout<<'\n';
            }
            ++i;
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
