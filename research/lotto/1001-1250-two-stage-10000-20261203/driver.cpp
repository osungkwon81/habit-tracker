#include "compression_driver.cpp"

namespace narrowed {
using Ten=compressed::Ten;
constexpr int per_source=1000;
constexpr int case_count=10000;
constexpr std::array<int,8> initial_sizes{64,72,80,96,112,128,144,160};
constexpr std::array<int,8> second_sizes{20,24,24,28,32,32,36,40};
constexpr std::array<int,8> starts{960,1000,1020,1040,1060,1100,1160,1200};
constexpr int max_initial=160;

std::vector<Pool> buckets(const Pool& ordered,Mask core) {
    std::vector<Pool> groups(21);
    for (Mask m:ordered) {
        const int sum_band=compressed::ball_sum(m)<111 ? 0 : compressed::ball_sum(m)<=166 ? 1 : 2;
        groups[count(m&core)*3+sum_band].push_back(m);
    }
    return groups;
}

Pool initial(const compressed::PoolOrdering& ranks,const std::vector<Pool>& groups,int rank,int scope,int config,Mask seed) {
    const Pool& order=ranks.ranked[rank];
    const int n=initial_sizes[config];
    const int start=starts[config];
    Pool pool;
    pool.reserve(n);
    switch (scope) {
        case 0:
            return Pool(order.begin()+start,order.begin()+start+n);
        case 1: {
            const int other=2200+static_cast<int>(fifth::mix(seed)%7000);
            for (int i=0;i<n;++i) pool.push_back(order[(i%2==0 ? start : other)+i/2]);
            return pool;
        }
        case 2: {
            constexpr int bins=8, band=size/bins;
            std::array<int,bins> offset{};
            for (int i=0;i<bins;++i) offset[i]=static_cast<int>(fifth::mix(seed^((i+1)*0x98c8714ULL))%(band-64));
            for (int i=0;i<n;++i) {
                const int j=(i+config)%bins;
                pool.push_back(order[j*band+offset[j]+i/bins]);
            }
            return pool;
        }
        case 3: {
            const Pool& other=ranks.ranked[(rank+1)%5];
            Membership seen;
            const int secondary=static_cast<int>(fifth::mix(seed^0x1394aa619ULL)%5500);
            int a=0,b=0;
            while (static_cast<int>(pool.size())<n) {
                const Mask m=pool.size()%2==0 ? order[start+a++] : other[secondary+b++];
                if (seen.add(m)) pool.push_back(m);
            }
            return pool;
        }
        default: return compressed::scatter(groups,n,config,seed^0xa2d713ebULL);
    }
}

using Distances=std::array<std::array<uint8_t,max_initial>,max_initial>;

Distances distances(const Pool& pool) {
    Distances d{};
    for (int i=0;i<static_cast<int>(pool.size());++i) for (int j=0;j<i;++j)
        d[i][j]=d[j][i]=count(pool[i]&pool[j]);
    return d;
}

std::vector<int> choose(const Pool& pool,const Distances& overlaps,const std::vector<int>& eligible,
                        int quantity,int policy,int anchor) {
    std::vector<int> result;
    result.reserve(quantity);
    std::array<int,max_initial> max{},sum{},pairs{},triples{},unused{};
    std::array<bool,max_initial> used{};
    Mask covered=0;
    for (int step=0;step<quantity;++step) {
        auto key=[&](int m) -> std::array<int,4> {
            switch (policy) {
                case 0: return {triples[m],sum[m],max[m],m};
                case 1: return {pairs[m],max[m],sum[m],m};
                case 2: return {max[m],sum[m],pairs[m],m};
                case 3: return {-unused[m],pairs[m],sum[m],m};
                default: return {4*triples[m]+pairs[m],sum[m],max[m],m};
            }
        };
        int winner=-1;
        if (step==0) winner=eligible[anchor%eligible.size()];
        else for (int t:eligible) if (!used[t] && (winner<0 || key(t)<key(winner))) winner=t;
        if (winner<0) throw std::runtime_error("compression stage exhausted");
        used[winner]=true;
        result.push_back(winner);
        covered|=pool[winner];
        for (int t:eligible) {
            const int k=overlaps[t][winner];
            max[t]=std::max(max[t],k);
            sum[t]+=k;
            pairs[t]+=k*(k-1)/2;
            triples[t]+=k*(k-1)*(k-2)/6;
            if (policy==3) unused[t]=count(pool[t]&~covered);
        }
    }
    return result;
}

struct Selection {int initial_id;Pool middle;Ten final;};

Selection run(const Pool& initial_pool,const Distances& overlaps,int id,int config,int policy) {
    const int n=initial_pool.size();
    const int m=second_sizes[config];
    std::vector<int> order(n);
    std::iota(order.begin(),order.end(),0);
    std::vector<int> middle;
    switch (policy) {
        case 0: 
            middle.assign(order.begin(),order.begin()+m);
            break;
        case 1:
            middle=choose(initial_pool,overlaps,order,m,1,0);
            break;
        case 2:
            for (int i=0;i<m;++i) middle.push_back(i%2==0?i/2:n/2+i/2);
            break;
        case 3:
            middle=choose(initial_pool,overlaps,order,m,3,config%3);
            break;
        default:
            for (int i=0;i<m;++i) middle.push_back((i%3)*(n/3)+i/3);
            break;
    }
    constexpr std::array<int,5> final_policy{0,0,2,1,4};
    const auto finals=choose(initial_pool,overlaps,middle,10,final_policy[policy],
                             policy==2?config%4:policy==3?config%3:0);
    Selection result{id,{},{}};
    result.middle.reserve(m);
    for (int i:middle) result.middle.push_back(initial_pool[i]);
    for (int i=0;i<10;++i) result.final[i]=initial_pool[finals[i]];
    return result;
}

std::string commitment(const std::vector<Selection>& choices,const std::vector<Pool>& first) {
    std::vector<Mask> content;
    content.reserve(choices.size()*50+200000);
    for (const auto& pool:first) {
        content.push_back(pool.size());
        content.insert(content.end(),pool.begin(),pool.end());
    }
    for (const auto& choice:choices) {
        content.push_back(choice.middle.size());
        content.insert(content.end(),choice.middle.begin(),choice.middle.end());
        content.insert(content.end(),choice.final.begin(),choice.final.end());
    }
    return hash(content);
}
}  // namespace narrowed

int main() {
    using namespace narrowed;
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
        std::vector<Pool> first;
        std::vector<Selection> choices;
        std::set<std::array<Mask,2>> unique;
        first.reserve(2000);
        choices.reserve(case_count);
        for (int source=0;source<10;++source) {
            const Mask root_seed=seed^((source+1)*0x91ac1de2ULL);
            const compressed::PoolOrdering order(*roots[source],history,consensus,recent,root_seed);
            for (int rank=0;rank<5;++rank) {
                const auto bins=buckets(order.ranked[rank],panels[1].mask);
                for (int scope=0;scope<5;++scope) for (int config=0;config<8;++config) {
                    const Mask salt=root_seed^((rank+1)*0x671b283ULL)^((scope+1)*0x8b81a2bULL)^((config+1)*0x4b174dd1ULL);
                    first.push_back(initial(order,bins,rank,scope,config,salt));
                    const auto overlaps=distances(first.back());
                    for (int method=0;method<5;++method) {
                        choices.push_back(run(first.back(),overlaps,first.size()-1,config,method));
                        unique.insert(compressed::set_fingerprint(choices.back().final));
                    }
                }
            }
        }
        if (choices.size()!=case_count) throw std::runtime_error("incorrect case count");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:roots) std::cout<<hash(*p)<<'\n';
        std::cout<<hash(Pool(final34.begin(),final34.end()))<<' '<<commitment(choices,first)<<' '<<unique.size()<<'\n';
        std::cout.flush();
        int target;
        if (!(std::cin>>target) || target!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:roots) emit(grade(*p,main,bonus));
        const bool old_short=std::find(short34.begin(),short34.end(),main)!=short34.end();
        std::cout<<compressed::packed_grade(final34,main,bonus)*2+int(old_short)<<'\n';
        std::vector<int> witnesses;
        for (int i=0;i<case_count;++i) {
            const auto& choice=choices[i];
            const auto& stage1=first[choice.initial_id];
            const bool in_stage1=consensus[i/per_source].contains(main) &&
                std::find(stage1.begin(),stage1.end(),main)!=stage1.end();
            const bool in_stage2=in_stage1 && std::find(choice.middle.begin(),choice.middle.end(),main)!=choice.middle.end();
            const int score=compressed::packed_grade(choice.final,main,bonus);
            std::cout<<score*4+2*int(in_stage1)+int(in_stage2)<<' ';
            if ((i+1)%per_source==0) std::cout<<'\n';
            if ((i%3==rep && (37*i+17+rep*23)%250==draw-1001) || score%1331>0)
                witnesses.push_back(i);
        }
        std::cout<<witnesses.size()<<'\n';
        for (int i:witnesses) {
            const auto& choice=choices[i];
            const auto& stage1=first[choice.initial_id];
            std::cout<<i<<' '<<stage1.size()<<' '<<choice.middle.size()<<' ';
            for (auto m:stage1) std::cout<<m<<' ';
            for (auto m:choice.middle) std::cout<<m<<' ';
            for (auto m:choice.final) std::cout<<m<<' ';
            std::cout<<'\n';
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
