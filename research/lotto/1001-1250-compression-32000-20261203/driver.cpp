#include "two_stage_driver.cpp"

namespace broad {
constexpr int per_source=3200;
constexpr int case_count=32000;
constexpr std::array<int,8> first_sizes{40,52,64,76,88,100,112,124};
constexpr std::array<int,8> middle_sizes{14,16,18,20,24,28,32,36};
constexpr std::array<int,8> starts{880,960,1000,1016,1040,1064,1120,1240};
constexpr int max_middle=36;
using Ten=compressed::Ten;

std::array<std::vector<Pool>,3> shapes(const Pool& ranked,Mask focus,const std::vector<Membership>& membership) {
    std::array<std::vector<Pool>,3> out;
    out[0].resize(21);
    out[1].resize(11);
    out[2].resize(49);
    for (Mask m:ranked) {
        const int sum=compressed::ball_sum(m);
        const int a=count(m&0x7fffULL),b=count((m>>15)&0x7fffULL);
        int support=0;
        for (const auto& pool:membership) support+=pool.contains(m);
        out[0][count(focus&m)*3+(sum<111?0:sum<=166?1:2)].push_back(m);
        out[1][support].push_back(m);
        out[2][a*7+b].push_back(m);
    }
    return out;
}

Pool initial(const compressed::PoolOrdering& ranking,const std::array<std::vector<Pool>,3>& groups,
              int rank,int mode,int config,Mask seed) {
    const Pool& order=ranking.ranked[rank];
    const int n=first_sizes[config],start=starts[config];
    if (mode==0) return Pool(order.begin()+start,order.begin()+start+n);
    if (mode>=4 && mode<=6) return compressed::scatter(groups[mode-4],n,config,seed);
    Pool result;
    result.reserve(n);
    const int offset=1800+fifth::mix(seed^0x7b8d12ULL)%7400;
    switch (mode) {
        case 1:
            for (int i=0;i<n;++i) result.push_back(order[(i%3==0 ? start+(i/3) : offset+(i/3)*2+(i%3-1))]);
            break;
        case 2: {
            const auto& other=ranking.ranked[(rank+2)%5];
            Membership seen;
            int a=0,b=0;
            while (static_cast<int>(result.size())<n) {
                const Mask m=result.size()%2==0 ? order[start+a++] : other[offset+b++];
                if (seen.add(m)) result.push_back(m);
            }
            break;
        }
        case 3: {
            constexpr int lanes=10,lane=size/lanes;
            std::array<int,lanes> offsets{};
            for (int j=0;j<lanes;++j) offsets[j]=fifth::mix(seed^((j+1)*0xe179f28ULL))%(lane-20);
            for (int i=0;i<n;++i) {
                const int j=(i+config)%lanes;
                result.push_back(order[j*lane+offsets[j]+i/lanes]);
            }
            break;
        }
        default: {
            int step=1+static_cast<int>(fifth::mix(seed)%size);
            while (std::gcd(step,size)!=1) ++step;
            for (int i=0;i<n;++i) result.push_back(order[(offset+i*step)%size]);
            break;
        }
    }
    return result;
}

void trim_with_key(const Pool& first,std::vector<int>& indices,int m,const std::vector<double>& scores) {
    std::partial_sort(indices.begin(),indices.begin()+m,indices.end(),[&](int a,int b){
        return scores[a]==scores[b] ? first[a]<first[b] : scores[a]>scores[b];
    });
    indices.resize(m);
}

Pool middle(const Pool& first,int config,int kind,Mask seed) {
    const int n=first.size(),m=middle_sizes[config];
    std::vector<int> indices(n);
    std::iota(indices.begin(),indices.end(),0);
    if (kind==0) {
        const int keep=m*3/4;
        std::mt19937_64 random(seed);
        std::shuffle(indices.begin()+keep,indices.end(),random);
        indices.resize(m);
    } else if (kind==1 || kind==2) {
        for (int i=0;i<m;++i) {
            indices[i]=kind==1 ? (i%4)*(n/4)+i/4 : (i*n/m+config)%n;
        }
        indices.resize(m);
    } else {
        std::array<int,45> frequency{};
        for (Mask a:first) while (a) {++frequency[__builtin_ctzll(a)];a&=a-1;}
        std::vector<double> values;
        values.reserve(n);
        for (int i=0;i<n;++i) {
            const Mask a=first[i];
            double rare=0, concentration=0;
            for (Mask bits=a;bits;bits&=bits-1) {
                const int f=frequency[__builtin_ctzll(bits)];
                rare+=1./f;
                concentration+=f;
            }
            const double noise=fifth::jitter(a,seed);
            values.push_back(kind==3 ? 4.*rare+.62*noise : .018*concentration+.32*noise-.008*i);
        }
        trim_with_key(first,indices,m,values);
    }
    Pool result;
    result.reserve(m);
    for (int i:indices) result.push_back(first[i]);
    return result;
}

using Overlaps=std::array<std::array<uint8_t,max_middle>,max_middle>;
Overlaps overlaps(const Pool& pool) {
    Overlaps out{};
    for (int i=0;i<static_cast<int>(pool.size());++i) for (int j=0;j<i;++j)
        out[i][j]=out[j][i]=count(pool[i]&pool[j]);
    return out;
}

Ten select(const Pool& pool,const Overlaps& shared,int policy,int config,Mask seed) {
    const int n=pool.size();
    Ten out{};
    if (policy==8) {
        Pool shuffled=pool;
        std::mt19937_64 random(seed);
        std::shuffle(shuffled.begin(),shuffled.end(),random);
        std::copy_n(shuffled.begin(),10,out.begin());
        return out;
    }
    std::array<int,max_middle> max{},sum{},pairs{},triples{};
    std::array<bool,max_middle> selected{};
    Mask used=0;
    for (int pick=0;pick<10;++pick) {
        int best=-1;
        auto key=[&](int i)->std::array<int,4> {
            switch (policy) {
                case 0: return {triples[i],sum[i],max[i],i};
                case 1: return {4*triples[i]+pairs[i]+i/3,max[i],sum[i],i};
                case 2: return {max[i],sum[i],pairs[i],i};
                case 3: return {pairs[i],sum[i],max[i],i};
                case 4: return {-count(pool[i]&~used),pairs[i],sum[i],i};
                case 5: return {triples[i],-count(pool[i]&~used),max[i],i};
                case 6: return {3*pairs[i]+sum[i]+i/4,triples[i],max[i],i};
                case 7: return {triples[i],max[i],sum[i],i};
                default: return {4*max[i]+sum[i],pairs[i],-count(pool[i]&~used),i};
            }
        };
        if (policy==5 && pick<3) best=pick;
        else if (policy==7 && pick==9) best=n-1;
        else {
            const int lower=policy==7 && pick==0 ? n*2/3 : 0;
            const int limit=policy==7 ? n-1 : policy==1 && pick==0 ? 1+config%4 : n;
            for (int i=lower;i<limit;++i)
                if (!selected[i] && (best<0 || key(i)<key(best))) best=i;
        }
        if (best<0) throw std::runtime_error("cannot select final tenth game");
        const Mask m=pool[best];
        selected[best]=true;
        out[pick]=m;
        used|=m;
        for (int j=0;j<n;++j) {
            const int k=shared[best][j];
            max[j]=std::max(max[j],k);
            sum[j]+=k;
            pairs[j]+=k*(k-1)/2;
            triples[j]+=k*(k-1)*(k-2)/6;
        }
    }
    return out;
}

struct FinalCase {int stage1,stage2;Ten games;};

std::string commitment(const std::vector<FinalCase>& cases,const std::vector<Pool>& first,const std::vector<Pool>& middle) {
    std::vector<Mask> buffer;
    buffer.reserve(cases.size()*26);
    for (const auto* list:{&first,&middle}) for (const auto& pool:*list) {
        buffer.push_back(pool.size());
        buffer.insert(buffer.end(),pool.begin(),pool.end());
    }
    for (const auto& c:cases) buffer.insert(buffer.end(),c.games.begin(),c.games.end());
    return hash(buffer);
}
}  // namespace broad
int main() {
    using namespace broad;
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
        const Mask seed4893=seed^(5*0x91ac1de2ULL);
        const compressed::PoolOrdering order4893(*roots[4],history,consensus,recent,seed4893);
        const auto& ordered4893=order4893.ranked[4];
        const auto groups4893=narrowed::initial(order4893,
            narrowed::buckets(ordered4893,panels[1].mask),4,2,2,
            seed4893^(5*0x671b283ULL)^(3*0x8b81a2bULL)^(3*0x4b174dd1ULL));
        const auto control4893=narrowed::run(groups4893,narrowed::distances(groups4893),0,2,2);

        std::vector<Pool> first,mids;
        std::vector<FinalCase> cases;
        std::set<std::array<Mask,2>> unique;
        first.reserve(3200);
        mids.reserve(16000);
        cases.reserve(case_count);
        for (int s=0;s<10;++s) {
            const Mask root_seed=seed^((s+1)*0x91ac1de2ULL);
            const compressed::PoolOrdering ordering(*roots[s],history,consensus,recent,root_seed);
            for (int rank=0;rank<5;++rank) {
                const auto groups=shapes(ordering.ranked[rank],panels[1].mask,consensus);
                for (int scope=0;scope<8;++scope) for (int config=0;config<8;++config) {
                    const Mask salt=root_seed^((rank+1)*0xe0573c9ULL)^((scope+1)*0xaff76b33ULL)^((config+1)*0xbc981a55ULL);
                    first.push_back(initial(ordering,groups,rank,scope,config,salt));
                    for (int mode=0;mode<5;++mode) {
                        mids.push_back(middle(first.back(),config,mode,salt^((mode+1)*0x41e79c33ULL)));
                        const auto d=overlaps(mids.back());
                        for (int selector=0;selector<2;++selector) {
                            const auto games=select(mids.back(),d,2*mode+selector,config,salt);
                            unique.insert(compressed::set_fingerprint(games));
                            cases.push_back({static_cast<int>(first.size()-1),static_cast<int>(mids.size()-1),games});
                        }
                    }
                }
            }
        }
        if (cases.size()!=case_count) throw std::runtime_error("incorrect experiment size");
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (auto p:roots) std::cout<<hash(*p)<<'\n';
        std::cout<<commitment(cases,first,mids)<<' '<<unique.size()<<'\n';
        std::cout.flush();
        int expected;
        if (!(std::cin>>expected) || expected!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || bonus>>45 || count(bonus)!=1 || (bonus&main)) return 2;
        for (auto p:roots) emit(grade(*p,main,bonus));
        auto has_main=[&](const Pool& pool){return std::find(pool.begin(),pool.end(),main)!=pool.end();};
        std::cout<<compressed::packed_grade(final34,main,bonus)*2+int(has_main(short34))<<' ';
        std::cout<<compressed::packed_grade(control4893.final,main,bonus)*4+2*int(has_main(groups4893))+int(has_main(control4893.middle))<<'\n';

        std::vector<bool> first_hit(first.size()),middle_hit(mids.size());
        for (std::size_t i=0;i<first.size();++i) {
            if (consensus[i/320].contains(main)) first_hit[i]=has_main(first[i]);
        }
        std::vector<int> audited;
        for (int i=0;i<case_count;++i) {
            const auto& c=cases[i];
            if (i%2==0 && first_hit[c.stage1]) middle_hit[c.stage2]=has_main(mids[c.stage2]);
            const int score=compressed::packed_grade(c.games,main,bonus);
            std::cout<<score*4+2*int(first_hit[c.stage1])+int(middle_hit[c.stage2])<<' ';
            if ((i+1)%per_source==0) std::cout<<'\n';
            if ((i%3==rep && (37*i+17+rep*23)%250==draw-1001) || score%1331>0) audited.push_back(i);
        }
        std::cout<<audited.size()<<'\n';
        for (int i:audited) {
            const auto& c=cases[i];
            const auto& part1=first[c.stage1];
            const auto& part2=mids[c.stage2];
            std::cout<<i<<' '<<part1.size()<<' '<<part2.size()<<' ';
            for (auto m:part1) std::cout<<m<<' ';
            for (auto m:part2) std::cout<<m<<' ';
            for (auto m:c.games) std::cout<<m<<' ';
            std::cout<<'\n';
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
