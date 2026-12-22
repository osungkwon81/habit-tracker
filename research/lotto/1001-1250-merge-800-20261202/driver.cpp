#include "fifth_driver.cpp"

namespace merged {
constexpr std::array<int,5> shared_rates{80,90,95,98,100};
constexpr std::array<std::array<int,2>,4> sides{{{90,5},{72,23},{50,45},{25,70}}};

Pool rebuild248(const Pool& case242,const Pool& case52,const Pool& ref51,const third::Panel& narrow,
                const std::array<Membership,4>& references,const fifth::Pairs& recent_pairs,Mask seed) {
    seed^=0x6e4217bdULL;
    const fifth::Probes probes(narrow,case242,seed);
    Membership sibling,stored;
    for (Mask m:case52) sibling.add(m);
    const auto banks=fifth::bank(ref51,probes,references,recent_pairs,seed^(2ULL*0x3bb69b223ULL));
    const auto order=fifth::retention_orders(case242,references[0],sibling,recent_pairs,seed)[2];
    Pool pool(order.begin(),order.begin()+11400);
    fifth::Pairs pairs{};
    fifth::Observed observables{};
    for (Mask m:pool) {
        stored.add(m);
        fifth::each_pair(m,[&](int i){++pairs[i];});
        Mask bits=probes.matches(m);
        while (bits) {
            ++observables[__builtin_ctzll(bits)];
            bits&=bits-1;
        }
    }
    auto candidates=fifth::rate(banks,stored,pairs,observables,600,seed);
    std::partial_sort(candidates.begin(),candidates.begin()+600,candidates.end(),[](const auto& a,const auto& b) {
        const double x=a.scores[2],y=b.scores[2];
        return x==y ? a.donor->ticket<b.donor->ticket : x>y;
    });
    for (int i=0;i<600;++i) pool.push_back(candidates[i].donor->ticket);
    return pool;
}

struct Pairing {
    Membership all;
    Pool shared,left,right;
    Pairing(const Pool& a,const Pool& b,Mask seed) {
        Membership right_tickets,left_tickets;
        for (Mask m:b) right_tickets.add(m);
        for (Mask m:a) {
            left_tickets.add(m);
            all.add(m);
            (right_tickets.contains(m)?shared:left).push_back(m);
        }
        for (Mask m:b) if (!left_tickets.contains(m)) {
            all.add(m);
            right.push_back(m);
        }
        if (shared.empty() || left.empty() || right.empty() || left.size()!=right.size())
            throw std::runtime_error("expected nonidentical source pools of equal size with an intersection");
        std::mt19937_64 rng(seed);
        for (Pool* p:{&shared,&left,&right}) std::shuffle(p->begin(),p->end(),rng);
    }
};

struct Donor {
    Mask m,hits;
    double biased;
};

std::vector<Donor> prepare(Pool pool,const fifth::Probes& probes,Mask seed) {
    std::mt19937_64 rng(seed);
    std::shuffle(pool.begin(),pool.end(),rng);
    std::vector<Donor> result;
    result.reserve(pool.size());
    for (Mask m:pool) result.push_back({m,probes.matches(m),fifth::jitter(m,seed^0xbbc82332ULL)});
    return result;
}

std::array<Pool,5> reservoir(const Pairing& pair,const std::array<const Pool*,6>& sources,
                             const third::Panel& narrow,const third::Panel& wide,Mask seed) {
    std::array<Pool,5> banks;
    std::mt19937_64 rng(seed);
    for (int i=0;i<5;++i) {
        auto& bank=banks[i];
        bank.reserve(10000);
        Membership own;
        if (i==3) {
            // Source order is alternated by original ticket ordinal in the historical banks.
            for (int j=0;j<size && bank.size()<15000;++j) for (const Pool* p:sources) {
                Mask m=(*p)[j];
                if (!pair.all.contains(m) && own.add(m)) bank.push_back(m);
            }
        } else {
            for (int attempts=0;bank.size()<10000;++attempts) {
                if (attempts==500000) throw std::runtime_error("could not populate new donor candidates");
                Mask m=0;
                switch (i) {
                    case 0: m=fourth::uniform(rng);break;
                    case 1: m=fourth::mutate(pair.shared[fourth::index(rng,pair.shared.size())],1,rng);break;
                    case 2: m=fifth::crossover(pair.left[fourth::index(rng,pair.left.size())],
                                               pair.right[fourth::index(rng,pair.right.size())],rng);break;
                    default: {
                        const int phase=bank.size()%4;
                        m=phase<2 ? narrow.sample(phase==0?2:4,rng) : wide.sample(phase==2?3:5,rng);
                        break;
                    }
                }
                if (!pair.all.contains(m) && own.add(m)) bank.push_back(m);
            }
        }
        if (bank.size()<12000-pair.shared.size()*80/100-2*(pair.left.size()*45/100))
            throw std::runtime_error("not enough outside-union donor tickets");
    }
    return banks;
}

std::vector<Pool> variants(const Pool& left,const Pool& right,const Pool& probe_source,
                           const std::array<const Pool*,6>& sources,const third::Panel& narrow,
                           const third::Panel& wide,Mask seed) {
    const Pairing pair(left,right,seed);
    const fifth::Probes probes(narrow,probe_source,seed);
    auto raw=reservoir(pair,sources,narrow,wide,seed^0xd9d058ffULL);
    std::array<std::vector<Donor>,5> banks;
    for (int i=0;i<5;++i) banks[i]=prepare(std::move(raw[i]),probes,seed^((i+1)*0xd921f6a1ULL));

    const auto observe=[&](fifth::Observed& observations,Mask m) {
        Mask h=probes.matches(m);
        while (h) {
            ++observations[__builtin_ctzll(h)];
            h&=h-1;
        }
    };
    std::vector<Pool> result;
    result.reserve(200);
    fifth::Observed shared_counts{};
    int copied=0;
    for (int pct:shared_rates) {
        const int shared_n=pair.shared.size()*pct/100;
        for (;copied<shared_n;++copied) observe(shared_counts,pair.shared[copied]);
        for (auto side:sides) {
            const int nleft=pair.left.size()*side[0]/100,nright=pair.right.size()*side[1]/100;
            auto observations=shared_counts;
            Pool retained;
            retained.reserve(size);
            retained.insert(retained.end(),pair.shared.begin(),pair.shared.begin()+shared_n);
            retained.insert(retained.end(),pair.left.begin(),pair.left.begin()+nleft);
            retained.insert(retained.end(),pair.right.begin(),pair.right.begin()+nright);
            for (int i=shared_n;i<static_cast<int>(retained.size());++i) observe(observations,retained[i]);
            const int remaining=size-retained.size();
            const float estimate=remaining*(20.f*9139)/8145060;
            Mask near=0, low=0, above=0, conditional=0;
            for (int i=0;i<fifth::all_probes;++i) {
                const float predicted=observations[i]+estimate;
                const Mask bit=Mask{1}<<i;
                if (predicted>=350 && predicted<=472) near|=bit;
                if (predicted>=160 && predicted<=228) low|=bit;
                if (predicted>=492) above|=bit;
                if (i>=fifth::fair_probes && predicted>=360 && predicted<=477) conditional|=bit;
            }
            for (const auto& bank:banks) {
                std::vector<std::pair<double,const Donor*>> scored;
                scored.reserve(std::min<int>(bank.size(),remaining*2+500));
                const int candidate_count=std::min<int>(bank.size(),remaining*2+500);
                for (int j=0;j<candidate_count;++j) {
                    const auto& d=bank[j];
                    scored.emplace_back(d.biased+.11*count(d.hits&near)+.09*count(d.hits&conditional)
                                            +.04*count(d.hits&low)-.10*count(d.hits&above),&d);
                }
                auto random_selected=retained;
                for (int j=0;j<remaining;++j) random_selected.push_back(bank[j].m);
                auto targeted_selected=retained;
                std::partial_sort(scored.begin(),scored.begin()+remaining,scored.end(),
                    [](const auto& a,const auto& b) {
                        return a.first==b.first ? a.second->m<b.second->m : a.first>b.first;
                    });
                for (int j=0;j<remaining;++j) targeted_selected.push_back(scored[j].second->m);
                result.push_back(std::move(random_selected));
                result.push_back(std::move(targeted_selected));
            }
        }
    }
    return result;
}
} // namespace merged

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
        namespace ref=finalsource::detail;
        const ref::Panel focus(panels[0].mask);
        ref::Rng random(seed^0x734aae29ULL^0x5e777fb9c330f1b7ULL);
        const Pool original=ref::unique_by_slot([&](int slot){return ref::ticket(focus,slot%2==0?2:5,random);});
        const Pool app=yesterday(panels[0].mask,seed^0x1d5ce8b77ULL,original);
        const Pool case52=fourth::rebuild52(app,panels,seed);
        const Pool case242=fifth::ref242(case52,app,seed);
        const Pool case51=third::case51(app,panels[6].mask,recent,seed).pool;
        std::array<Membership,4> refs;
        const std::array<const Pool*,4> prior{&app,&case52,&case242,&case51};
        for (int i=0;i<4;++i) for (Mask m:*prior[i]) refs[i].add(m);
        fifth::Pairs recent_pairs{};
        for (Mask m:recent) fifth::each_pair(m,[&](int i){++recent_pairs[i];});
        const Pool case248=merged::rebuild248(case242,case52,case51,panels[1],refs,recent_pairs,seed);
        const std::array<const Pool*,5> references{&app,&case52,&case242,&case51,&case248};
        const std::array<const Pool*,6> reserve{&app,&case52,&case242,&case51,&case248,&original};
        const std::array<std::array<const Pool*,2>,4> groups{{
            {&case242,&case248},{&case242,&case51},{&case248,&case52},{&case242,&app}}};
        std::array<std::vector<Pool>,4> generated;
        std::set<std::array<Mask,2>> unique;
        for (int i=0;i<4;++i) {
            generated[i]=merged::variants(*groups[i][0],*groups[i][1],*groups[i][0],reserve,
                                          panels[1],panels[0],seed^((i+1)*0x8ad6737c51ULL));
            for (const Pool& pool:generated[i]) unique.insert(fifth::key(pool));
        }
        if (unique.size()!=800) throw std::runtime_error("two pools share the same unordered set");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:references) std::cout<<hash(*p)<<'\n';
        for (const auto& group:generated) for (const auto& pool:group) std::cout<<hash(pool)<<'\n';
        std::cout.flush();
        int verified;
        if (!(std::cin>>verified) || verified!=draw) return 2;
        Mask main=read_mask(),bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:references) emit(grade(*p,main,bonus));
        int i=0;
        for (const auto& group:generated) for (const auto& pool:group) {
            emit(grade(pool,main,bonus));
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
