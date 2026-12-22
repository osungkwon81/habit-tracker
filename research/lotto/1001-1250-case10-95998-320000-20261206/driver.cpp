#include "raw10.hpp"

namespace next10 {

using rounds::Ten;
using rounds::ProbeBits;
constexpr std::array<int,10> first_counts{72,96,112,128,144,160,176,192,208,224};
constexpr std::array<int,10> middle_counts{20,24,28,32,40,48,56,64,72,84};
constexpr std::array<int,6> top_spans{1800,2400,3000,3600,4800,7200};
constexpr int scope_count=8, middle_methods=10, final_methods=40;
constexpr std::array<std::array<double,4>,10> weights{{
    { .43,-.18,.12,0}, { .25,-.10,.08,0}, { .67,-.22,.10,0}, { .43,0,.12,0}, { .43,-.30,.28,0},
    { .32,.24,.20,0}, { .27,.10,.41,0}, { .43,-.18,.12,.10}, { .31,.05,.20,-.09}, { .24,.15,.33,.12}
}};
constexpr int cases=weights.size()*scope_count*first_counts.size()*middle_methods*final_methods;
static_assert(cases==320000);

Pool first(const Pool& primary,const std::array<Pool,5>& ranked,int scope,int width,Mask seed) {
    const int n=first_counts[width];
    Pool out;
    out.reserve(n);
    Membership seen;
    for (int i=0;i<n;++i) {
        const int rank=scope==6 && i%3==2 ? 1 : scope==7 && i%2==1 ? 3 : 2;
        const auto& order=rank==2 ? primary : ranked[rank];
        const int offset=scope==7 && rank==2 ? 600 : 0;
        const int span=scope<6 ? top_spans[scope] : scope==6 ? 3600 : 5400;
        const int a=offset+i*span/n,b=offset+(i+1)*span/n;
        const Mask key=fifth::mix(seed^i);
        for (int j=0;j<b-a;++j) {
            const Mask m=order[a+(key+j)%(b-a)];
            if (seen.add(m)) {out.push_back(m);break;}
        }
        if (int(out.size())!=i+1) {
            for (Mask m:order) if (seen.add(m)) {out.push_back(m);break;}
        }
    }
    return out;
}

Pool middle(const Pool& pool,const review::Frequencies& number_count,int w,int method,Mask seed) {
    const int n=pool.size(), k=middle_counts[w];
    if (method==0) return Pool(pool.begin(),pool.begin()+k);
    if (method==1) {
        Pool out;
        for (int i=0;i<k;++i) {
            const int a=i*n/k,b=(i+1)*n/k;
            out.push_back(pool[a+fifth::mix(seed^i)%(b-a)]);
        }
        return out;
    }
    if (method>=2 && method<=7) {
        std::vector<Pool> bins(method==5?16:method==6?28:method==7?7:10);
        constexpr Mask low=(Mask(1)<<15)-1, high=low<<30;
        for (auto ticket:pool) {
            const int sum=compressed::ball_sum(ticket);
            const int l=count(ticket&low),h=count(ticket&high);
            const int range=63-__builtin_clzll(ticket)-__builtin_ctzll(ticket);
            int bucket=0;
            switch (method) {
            case 2: bucket=std::clamp((sum-52)/17,0,9);break;
            case 3: bucket=std::clamp((sum-69)/13,0,9);break;
            case 4: bucket=std::clamp((sum-79)/11,0,9);break;
            case 5: bucket=std::clamp((sum-64)/22,0,7)*2+(range>30);break;
            case 6: bucket=l*7-l*(l-1)/2+h;break;
            case 7: bucket=count(ticket&0x155555555555ULL);break;
            }
            bins[bucket].push_back(ticket);
        }
        return compressed::scatter(bins,k,method,seed);
    }
    std::vector<int> indices(n);
    std::vector<double> points(n);
    std::iota(indices.begin(),indices.end(),0);
    for (int i=0;i<n;++i) {
        double appearances=0;
        for (Mask m=pool[i];m;m&=m-1) {
            const int f=number_count[__builtin_ctzll(m)];
            appearances+=method==8 ? 4.2/f : .011*f;
        }
        points[i]=appearances+fifth::jitter(pool[i],seed)*.45;
    }
    broad::trim_with_key(pool,indices,k,points);
    Pool out;
    for (int i:indices) out.push_back(pool[i]);
    return out;
}

int anchor(const Pool& pool,int style,Mask seed) {
    const int n=pool.size();
    if (style==4) return -1;
    if (style==0) return 0;
    if (style==1) return n/2;
    if (style==2) return n-1;
    return fifth::mix(seed)%n;
}

void exchange(const Pool& pool,const refine::Exposure& risk,std::array<int,10>& chosen,
              int steps,bool prioritize_worst) {
    const int n=pool.size();
    std::array<bool,middle_counts.back()> selected{};
    for (int i:chosen) selected[i]=true;
    for (int step=0;step<steps;++step) {
        int worst=0;
        for (int a=0;a<10;++a) for (int b=0;b<a;++b) worst=std::max(worst,risk.at(chosen[a],chosen[b]));
        int best_delta=0, drop=-1, add=-1;
        for (int a=0;a<10;++a) {
            int before=0,worst_other=0;
            for (int b=0;b<10;++b) if (b!=a) {
                before+=risk.at(chosen[a],chosen[b]);
                if (prioritize_worst) for (int c=0;c<b;++c) if (c!=a)
                    worst_other=std::max(worst_other,risk.at(chosen[b],chosen[c]));
            }
            for (int i=0;i<n;++i) if (!selected[i]) {
                int total=0,max_pair=worst_other;
                const auto* row=risk.row(i);
                for (int b=0;b<10;++b) if (a!=b) {
                    total+=row[chosen[b]];
                    if (prioritize_worst) max_pair=std::max(max_pair,int(row[chosen[b]]));
                }
                const int delta=total-before+(prioritize_worst ? 3*(max_pair-worst) : 0);
                if (delta<best_delta) {best_delta=delta;drop=a;add=i;}
            }
        }
        if (drop<0) break;
        selected[chosen[drop]]=false;
        chosen[drop]=add;
        selected[add]=true;
    }
}

Ten choose(const Pool& pool,const refine::Exposure& risk,const std::vector<ProbeBits>& potential,int method,Mask seed) {
    const int family=method/5, style=method%5;
    if (family==0) {
        constexpr std::array<int,5> simple{1,2,3,5,9};
        return refine::lightweight(pool,simple[style],seed);
    }
    const int n=pool.size();
    std::array<int,middle_counts.back()> total{},maximum{},jitter{};
    std::array<bool,middle_counts.back()> selected{};
    std::array<int,10> chosen{};
    std::array<int,45> used{};
    for (int i=0;i<n;++i) jitter[i]=fifth::mix(seed^pool[i])%83;
    ProbeBits covered{};
    Mask used_mask=0;
    for (int slot=0;slot<10;++slot) {
        int best=slot==0 ? anchor(pool,style,seed) : -1,best_score=0;
        if (best<0) for (int i=0;i<n;++i) if (!selected[i]) {
            int cost=jitter[i],new_numbers=count(pool[i]&~used_mask);
            switch (family) {
            case 1: cost+=total[i]-15*new_numbers;break;
            case 2: cost+=2*maximum[i]+total[i]/2;break;
            case 3: cost+=(slot%2==0 ? total[i] : maximum[i]*2)-24*new_numbers;break;
            case 4:
                cost+=total[i]/2;
                for (Mask m=pool[i];m;m&=m-1) {
                    const int uses=used[__builtin_ctzll(m)];
                    cost+=20*uses+14*uses*uses;
                }
                break;
            case 5:
                cost+=total[i]/2-10*new_numbers;
                for (int k=0;k<3;++k) cost-=(64+style*32)*count(potential[i][k]&~covered[k]);
                break;
            case 6: cost+=2*maximum[i]+total[i]/2;break;
            case 7: cost+=2*maximum[i]+total[i]/2-15*new_numbers;break;
            }
            if (best<0 || cost<best_score) {best=i;best_score=cost;}
        }
        chosen[slot]=best;
        selected[best]=true;
        used_mask|=pool[best];
        if (family==4) for (Mask m=pool[best];m;m&=m-1) ++used[__builtin_ctzll(m)];
        if (family==5) for (int k=0;k<3;++k) covered[k]|=potential[best][k];
        const auto* row=risk.row(best);
        for (int i=0;i<n;++i) {
            total[i]+=row[i];
            maximum[i]=std::max(maximum[i],int(row[i]));
        }
    }
    if (family>=6) exchange(pool,risk,chosen,1+(family==7 && style>=3),family==7);
    Ten games{};
    for (int i=0;i<10;++i) games[i]=pool[chosen[i]];
    return games;
}

std::array<Ten,3> controls(const RawTen& raw,const std::vector<third::Panel>& panels,Mask seed) {
    const auto groups=focus10::groups(raw.ranked[2],raw.points,panels[1].mask);
    const Mask first_seed=seed^(3*0xdbf662aULL)^(10*0x1d2ba63ULL)^(10*0x6216dbf3ULL);
    const Mask middle_seed=first_seed^(8*0x41037baULL);
    const Mask final_seed=middle_seed^(38*0x74fb9263ULL);
    const auto first95998=refine::first(raw.ranked,groups,2,9,9,first_seed);
    const auto mid95998=refine::middle(first95998,review::counts(first95998),9,7,middle_seed);
    const Ten final95998=refine::greedy(mid95998,refine::Exposure(mid95998,true),{},37,final_seed);

    const auto old_groups=focus10::groups(raw.ranked[0],raw.points,panels[1].mask);
    const Mask old_first_seed=seed^0x571fcd5bULL^(8*0xb879064ULL)^(6*0x5159b11ULL);
    const Mask old_middle_seed=old_first_seed^(8*0x33b68fccULL);
    const auto first12155=rounds::first(raw.ranked,old_groups,0,7,5,old_first_seed);
    const auto mid12155=rounds::middle(first12155,review::counts(first12155),5,7,old_middle_seed);
    const Ten final12155=rounds::choose(mid12155,{},14,old_middle_seed^(15*0x1c55547bULL));
    return {final95998,final12155,last::uniform_from_root(raw.pool,seed^0x8036a401de6ULL)};
}

}  // namespace next10

int main() {
    using namespace next10;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if (rounds::risk.front()!=400 || rounds::risk.back()!=194130) return 2;
    int n;
    if (!(std::cin>>n) || n<0 || n>cases) return 2;
    const bool full=n==0;
    if (full) n=cases;
    std::vector<int> ids(n);
    if (full) std::iota(ids.begin(),ids.end(),0);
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
        const auto raw=source(panels,past,seed);
        const auto baseline=controls(raw,panels,seed);
        const rounds::ProbeBank probes(raw.pool,seed^0x5ae96ed33ULL);
        std::vector<Pool> firsts,mids;
        std::vector<broad::FinalCase> outputs;
        firsts.reserve(800);mids.reserve(8000);outputs.reserve(n);
        std::unordered_set<Mask> portfolios;
        portfolios.reserve(n*2);
        auto current=ids.begin();
        constexpr int per_weight=cases/weights.size();
        for (int g=0;g<int(weights.size()) && current!=ids.end();++g) {
            if (*current>=(g+1)*per_weight) continue;
            const auto& weight=weights[g];
            const Mask rank_seed=seed^0x5911d7bb3ULL^(3*0xa8a45d3fULL);
            const Pool primary=g==0 ? raw.ranked[2] : review::ordered(raw.pool,[&](Mask ticket) {
                const auto& p=raw.points.at(ticket);
                return fifth::jitter(ticket,rank_seed)+weight[0]*p.recent+weight[1]*p.middle+
                    weight[2]*p.long_term+weight[3]*p.common;
            });
            for (int s=0;s<scope_count && current!=ids.end();++s) for (int w=0;w<int(first_counts.size()) && current!=ids.end();++w) {
                const int group=g*per_weight+(s*first_counts.size()+w)*middle_methods*final_methods;
                if (*current>=group+middle_methods*final_methods) continue;
                const Mask fs=seed^((s+1)*0xb0044de67ULL)^((w+1)*0x324eb4567ULL);
                firsts.push_back(first(primary,raw.ranked,s,w,fs));
                const auto frequency=review::counts(firsts.back());
                for (int m=0;m<middle_methods && current!=ids.end();++m) {
                    const int block=group+m*final_methods;
                    if (*current>=block+final_methods) continue;
                    const Mask ms=fs^((m+1)*0x8eefdc61ULL);
                    mids.push_back(middle(firsts.back(),frequency,w,m,ms));
                    const auto& pool=mids.back();
                    if (pool.size()!=middle_counts[w]) return 2;
                    const auto greed=std::lower_bound(current,ids.end(),block+5);
                    const refine::Exposure risk(pool,greed!=ids.end() && *greed<block+final_methods);
                    std::vector<ProbeBits> potential;
                    const auto hypo=std::lower_bound(current,ids.end(),block+25);
                    if (hypo!=ids.end() && *hypo<block+30) for (Mask ticket:pool) potential.push_back(probes.get(ticket));
                    while (current!=ids.end() && *current<block+final_methods) {
                        if (*current<block) return 2;
                        const int method=*current-block;
                        const auto final=choose(pool,risk,potential,method,ms^((method+1)*0x918e1a1bULL));
                        outputs.push_back({int(firsts.size()-1),int(mids.size()-1),final});
                        const auto sig=compressed::set_fingerprint(final);
                        portfolios.insert(fifth::mix(sig[0])^sig[1]);
                        ++current;
                    }
                }
            }
        }
        if (int(outputs.size())!=n) return 2;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        std::cout<<hash(raw.pool)<<' '<<broad::commitment(outputs,firsts,mids)<<' '<<portfolios.size()<<'\n'<<std::flush;

        int check;
        if (!(std::cin>>check) || check!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || count(bonus)!=1 || bonus>>45 || (main&bonus)) return 2;
        review::byte_counts(raw.pool,main,bonus);
        for (const auto& ten:baseline) std::cout<<compressed::packed_grade(ten,main,bonus)<<' ';
        std::cout<<'\n';
        for (const auto& ten:baseline) {
            for (Mask ticket:ten) std::cout<<ticket<<' ';
            std::cout<<'\n';
        }
        std::vector<int> audited;
        for (int i=0;i<n;++i) {
            const int packed=compressed::packed_grade(outputs[i].games,main,bonus);
            std::cout<<packed<<' ';
            const int id=ids[i];
            if (!full || (id%3==rep && (id*37+11+rep*23)%250==draw-1001) || packed%1331>0) audited.push_back(i);
        }
        std::cout<<'\n'<<audited.size()<<'\n';
        for (int i:audited) {
            const auto& row=outputs[i];
            std::cout<<ids[i]<<' ';
            for (Mask ticket:row.games) {
                const auto& mid=mids[row.stage2];
                const auto& first=firsts[row.stage1];
                if (std::find(mid.begin(),mid.end(),ticket)==mid.end() ||
                    std::find(first.begin(),first.end(),ticket)==first.end())
                    throw std::runtime_error("final ticket not in earlier stages");
                std::cout<<ticket<<' ';
            }
            std::cout<<'\n';
        }
        std::cout<<std::flush;
    }
    return std::cin.eof()?0:1;
}
