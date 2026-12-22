#include "third_driver.cpp"

namespace fourth {
constexpr std::array<int,5> keep_sizes{6000,8400,10200,11400,11640};

int index(std::mt19937_64& rng,int size) {
    return finalsource::detail::uniform_index(rng,size);
}

Pool rebuild52(const Pool& app, const std::vector<third::Panel>& panels,Mask seed) {
    const auto ordering=third::retention_orders(app,panels[0].mask,panels[6].mask,seed);
    Pool retained(ordering[1].begin(),ordering[1].begin()+3600);
    const third::Probes probes(panels[0],app,seed);
    third::Expected counts{};
    third::ExpectedTable probabilities{};
    third::Strata available{};
    for (int p=0;p<7;++p) {
        available[p]=panels[p].capacity;
        for (int h=0;h<=6;++h) for (int i=0;i<third::probe_count;++i)
            probabilities[p][h][i]=panels[p].probability[h][count(panels[p].mask&probes.masks[i])];
    }
    Membership seen, baseline;
    for (Mask m:app) baseline.add(m);
    for (Mask m:retained) {
        seen.add(m);
        for (int p=0;p<7;++p) --available[p][count(m&panels[p].mask)];
        for (int i=0;i<third::probe_count;++i) counts[i]+=count(m&probes.masks[i])==3;
    }
    const auto mix=third::choose(third::policies[1],8400,counts,probabilities,probes,available);
    return third::generate_case(retained,seen,baseline,panels,mix,seed).pool;
}

std::array<Pool,4> orders(const Pool& primary,const Pool& alternate,const third::Panel& narrow,Mask seed) {
    std::array<Pool,4> result;
    result[0]=primary;
    std::mt19937_64 rng(seed ^ 0x2dd9a37f49ULL);
    std::shuffle(result[0].begin(),result[0].end(),rng);
    Membership hybrid;
    for (Mask m:alternate) hybrid.add(m);
    std::vector<int> frequency(45*45*45);
    std::array<int,7> counts{};
    for (Mask m:primary) {
        ++counts[count(m&narrow.mask)];
        third::triples(m,[&](int i){++frequency[i];});
    }
    std::vector<std::array<double,3>> scores;
    scores.reserve(size);
    for (Mask m:primary) {
        double jitter=std::generate_canonical<double,53>(rng), rarity=0.;
        third::triples(m,[&](int i){rarity+=1./frequency[i];});
        int h=count(m&narrow.mask);
        double density=counts[h]/static_cast<double>(size);
        double fair=narrow.capacity[h]/8145060.;
        scores.push_back({jitter+0.65*hybrid.contains(m),jitter+2.5*rarity,
            jitter+0.28*std::log1p(fair/density)});
    }
    std::vector<int> priority(size);
    for (int j=1;j<4;++j) {
        std::iota(priority.begin(),priority.end(),0);
        std::stable_sort(priority.begin(),priority.end(),[&](int a,int b){
            return scores[a][j-1]>scores[b][j-1];
        });
        result[j].reserve(size);
        for (int i:priority) result[j].push_back(primary[i]);
    }
    return result;
}

Mask uniform(std::mt19937_64& rng) {
    Mask m=0;
    while (count(m)<6) m|=Mask{1}<<index(rng,45);
    return m;
}

Mask mutate(Mask anchor,int swaps,std::mt19937_64& rng) {
    Mask m=anchor;
    while (count(m)>6-swaps) m&=~(Mask{1}<<index(rng,45));
    while (count(m)<6) {
        Mask bit=Mask{1}<<index(rng,45);
        if (!(bit&anchor)) m|=bit;
    }
    return m;
}

std::vector<third::Panel> panels_for(const Pool& masks) {
    std::vector<third::Panel> result;
    result.reserve(masks.size());
    for (Mask m:masks) result.emplace_back(m);
    return result;
}

std::vector<third::Panel> preferred_shells(const third::Probes& probes,const third::Expected& kept,int donor_size) {
    std::vector<int> candidates;
    for (int i=7*third::fair_per_stratum;i<third::probe_count;++i) candidates.push_back(i);
    const float uniform_add=donor_size*(20.f*9139)/8145060;
    std::stable_sort(candidates.begin(),candidates.end(),[&](int a,int b){
        return std::abs(380.f-uniform_add-kept[a])<std::abs(380.f-uniform_add-kept[b]);
    });
    Pool focus;
    for (int j=0;j<12;++j) focus.push_back(probes.masks[candidates[j]]);
    return panels_for(focus);
}

constexpr std::array<third::Policy,3> focused{{
    {{1,1,0},{0,0,0},1.f,.22f,.12f,.12f},
    {{1,0,0},{3,2,0},.60f,.65f,.12f,.30f},
    {{1,0,6},{3,1,1},.45f,.65f,.30f,.40f}
}};

Pool fill(const Pool& kept,const Membership& retained,const Pool& alternate,
          const std::vector<third::Panel>& historical_shells,const std::vector<third::Panel>& estimated_shells,
          int method,Mask seed) {
    Pool result=kept;
    result.reserve(size);
    auto seen=retained;
    std::mt19937_64 rng(seed^((method+1)*0x8f076120a7ULL));
    for (int attempts=0;result.size()<size;++attempts) {
        if (attempts==3000000) throw std::runtime_error("replacement stream exhausted");
        Mask m;
        const int donor=result.size()-kept.size();
        switch (method) {
            case 0: m=uniform(rng);break;
            case 1: m=alternate[index(rng,size)];break;
            case 2: m=mutate(kept[index(rng,kept.size())],1,rng);break;
            case 3: m=mutate(kept[index(rng,kept.size())],2,rng);break;
            case 4: m=historical_shells[donor%historical_shells.size()].sample(3,rng);break;
            case 5: m=estimated_shells[donor%estimated_shells.size()].sample(3,rng);break;
            default: m=donor%2==0 ? uniform(rng) :
                estimated_shells[(donor/2)%estimated_shells.size()].sample(3,rng);break;
        }
        if (seen.add(m)) result.push_back(m);
    }
    return result;
}

std::vector<Pool> variants(const Pool& root,const Pool& other,const Pool& recent,
                           const std::vector<third::Panel>& panels,Mask seed) {
    const third::Probes probes(panels[1],root,seed^0xe91dbae043ULL);
    third::ExpectedTable probabilities{};
    for (int p=0;p<7;++p) for (int h=0;h<=6;++h) for (int i=0;i<third::probe_count;++i)
        probabilities[p][h][i]=panels[p].probability[h][count(panels[p].mask&probes.masks[i])];
    const auto histories=panels_for(recent);
    Membership parent;
    for (Mask m:root) parent.add(m);
    std::vector<Pool> result;
    result.reserve(200);
    for (const Pool& order:orders(root,other,panels[1],seed)) {
        third::Expected observed{};
        third::Strata available{};
        for (int p=0;p<7;++p) available[p]=panels[p].capacity;
        Membership seen;
        int done=0;
        for (int kept_size:keep_sizes) {
            for (;done<kept_size;++done) {
                const Mask m=order[done];
                seen.add(m);
                for (int p=0;p<7;++p) --available[p][count(m&panels[p].mask)];
                for (int i=0;i<third::probe_count;++i) observed[i]+=count(m&probes.masks[i])==3;
            }
            Pool kept(order.begin(),order.begin()+kept_size);
            const auto boost=preferred_shells(probes,observed,size-kept_size);
            for (int method=0;method<7;++method) result.push_back(fill(kept,seen,other,histories,boost,method,seed));
            for (const auto& policy:focused) {
                auto mix=third::choose(policy,size-kept_size,observed,probabilities,probes,available);
                result.push_back(third::generate_case(kept,seen,parent,panels,mix,seed).pool);
            }
        }
    }
    return result;
}
} // namespace fourth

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
        auto app_variants=fourth::variants(app,case52,recent,panels,seed^0xc95711adULL);
        auto case_variants=fourth::variants(case52,app,recent,panels,seed^0x45b02d199ULL);
        std::array<const std::vector<Pool>*,2> all{&app_variants,&case_variants};
        std::cout<<"READY "<<draw<<' '<<rep<<'\n'<<hash(app)<<'\n'<<hash(case52)<<'\n';
        for (auto group:all) for (const auto& pool:*group) std::cout<<hash(pool)<<'\n';
        std::cout.flush();
        int verified;
        if (!(std::cin>>verified) || verified!=draw) return 2;
        Mask main=read_mask(),bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        emit(grade(app,main,bonus));
        emit(grade(case52,main,bonus));
        int i=0;
        for (auto group:all) for (const auto& pool:*group) {
            emit(grade(pool,main,bonus));
            if ((37*i+17+rep*23)%250==draw-1001) {
                for (Mask m:pool) std::cout<<m<<' ';
                std::cout<<'\n';
            }
            ++i;
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
