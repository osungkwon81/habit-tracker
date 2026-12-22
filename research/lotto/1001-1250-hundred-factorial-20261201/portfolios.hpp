#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <utility>
#include <vector>

namespace hport {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Picks = std::vector<int>;
using Six = std::array<int,6>;
using Rng = std::mt19937_64;

inline int index(Rng& rng, int n) { return std::uniform_int_distribution<int>(0,n-1)(rng); }

inline Picks sample(Picks& order, int n, Rng& rng) {
    n=std::min(n,static_cast<int>(order.size()));
    for(int i=0;i<n;++i) std::swap(order[i],order[i+index(rng,static_cast<int>(order.size())-i)]);
    return Picks(order.begin(),order.begin()+n);
}

inline Six decode(Mask m) {
    if ((m >> 45) || __builtin_popcountll(m)!=6) throw std::invalid_argument("invalid 6/45 mask");
    Six result{};
    for(int& v:result) { v=__builtin_ctzll(m); m&=m-1; }
    return result;
}

inline int distance(const Six& a, const Six& b) {
    int d=0;
    for(int j=0;j<6;++j) d+=std::abs(a[j]-b[j]);
    return d;
}

inline Picks column_pairs(const Pool& p,const std::vector<Six>& tickets,const Pool& h,Rng rng) {
    std::array<std::vector<int>,6> columns;
    for(auto m:h) {
        auto balls=decode(m);
        for(int j=0;j<6;++j) columns[j].push_back(balls[j]);
    }
    std::array<Six,10> target{};
    const int n=static_cast<int>(h.size());
    for(int j=0;j<6;++j) {
        auto& col=columns[j];
        std::sort(col.begin(),col.end());
        std::array<int,5> strata{0,1,2,3,4};
        std::shuffle(strata.begin(),strata.end(),rng);
        for(int k=0;k<5;++k) {
            int lo=strata[k]*n/10, hi=(strata[k]+1)*n/10;
            int rank=lo+index(rng,hi-lo);
            int flip=index(rng,2);
            target[2*k+flip][j]=col[rank];
            target[2*k+1-flip][j]=col[n-1-rank];
        }
    }
    for(auto& t:target) {
        std::sort(t.begin(),t.end());
        int prev=-1;
        for(int j=0;j<6;++j) { t[j]=std::clamp(t[j],prev+1,39+j); prev=t[j]; }
    }
    Picks order(p.size());
    std::iota(order.begin(),order.end(),0);
    auto bank=sample(order,640,rng);
    Picks result;
    std::array<int,45> uses{};
    std::vector<bool> taken(p.size());
    for(int k=0;k<5;++k) {
        std::array<std::vector<std::pair<int,int>>,2> lists;
        for(int pos:bank) if(!taken[pos]) {
            int reuse=0;
            for(int b:tickets[pos]) reuse+=uses[b];
            for(int side=0;side<2;++side)
                lists[side].emplace_back(distance(tickets[pos],target[2*k+side])+2*reuse,pos);
        }
        for(auto& list:lists) {
            int keep=std::min<int>(48,list.size());
            std::partial_sort(list.begin(),list.begin()+keep,list.end());
            list.resize(keep);
        }
        int best=std::numeric_limits<int>::max(),left=-1,right=-1;
        for(auto a:lists[0]) for(auto b:lists[1]) if(a.second!=b.second) {
            int score=a.first+b.first+5*__builtin_popcountll(p[a.second]&p[b.second]);
            if(score<best) {best=score;left=a.second;right=b.second;}
        }
        for(int v:{left,right}) {
            result.push_back(v); taken[v]=true;
            for(int ball:tickets[v]) ++uses[ball];
        }
    }
    return result;
}

inline Picks race(const Pool& p,const Pool& h,Rng rng) {
    Picks order(p.size());
    std::iota(order.begin(),order.end(),0);
    std::array<Picks,32> slates;
    for(auto& slate:slates) slate=sample(order,10,rng);
    Picks live(32);
    std::iota(live.begin(),live.end(),0);
    for(int stage=0;stage<3;++stage) {
        std::array<int,32> utility{};
        for(int id:live) {
            for(int t=stage*52;t<(stage+1)*52;++t) {
                int best=0,prized=0;
                for(int v:slates[id]) {
                    int hits=__builtin_popcountll(p[v]&h[t]);
                    best=std::max(best,hits);
                    prized+=hits>=3;
                }
                utility[id]+=(best>=2)+8*(best>=3)+16*(best>=4)+24*(best>=5)+2*(prized>=2);
            }
        }
        std::stable_sort(live.begin(),live.end(),[&](int a,int b){return utility[a]>utility[b];});
        live.resize(stage==2 ? 1 : live.size()/2);
    }
    return slates[live[0]];
}

// Fixed contiguous partitions. The cost is evaluated for the whole slate after each substitution.
constexpr std::array<int,4> widths{3,5,9,15};
constexpr std::array<int,4> weights{1,2,4,4};
constexpr std::array<int,4> offsets{0,3,8,17};
using Feature = std::array<unsigned char,24>;
inline Feature bands(const Six& ticket) {
    Feature f{};
    for(int level=0;level<4;++level) for(int j=0;j<6;++j)
        f[6*level+j]=static_cast<unsigned char>(offsets[level]+ticket[j]*widths[level]/45);
    return f;
}

inline Picks multiscale(const Pool& p,const std::vector<Six>& tickets,Rng rng) {
    Picks order(p.size());
    std::iota(order.begin(),order.end(),0);
    Picks bank=sample(order,160,rng);
    Picks selected(10);
    std::iota(selected.begin(),selected.end(),0);
    std::array<int,45> freq{};
    for(const auto& ticket:tickets) for(int b:ticket) ++freq[b];
    std::array<int,32> expected{}, current{};
    for(int level=0;level<4;++level) for(int b=0;b<45;++b)
        expected[offsets[level]+b*widths[level]/45]+=freq[b];
    for(auto& v:expected) v=static_cast<int>((1000LL*v+p.size()/2)/p.size());
    std::vector<Feature> features;
    for(int id:bank) features.push_back(bands(tickets[id]));
    std::vector<bool> occupied(bank.size());
    for(int k:selected) {
        occupied[k]=true;
        for(int j:features[k]) ++current[j];
    }
    for(int pass=0;pass<2;++pass) for(int seat=0;seat<10;++seat) {
        int old=selected[seat];
        for(int j:features[old]) --current[j];
        int fixed_max=0;
        for(int a=0;a<10;++a) if(a!=seat) for(int b=a+1;b<10;++b) if(b!=seat)
            fixed_max=std::max(fixed_max,__builtin_popcountll(p[bank[selected[a]]]&p[bank[selected[b]]]));
        auto cost=[&](int k) {
            int change=0;
            for(int level=0;level<4;++level) for(int i=6*level,end=i+6;i<end;) {
                const int j=features[k][i++];
                int c=1;
                while(i<end && features[k][i]==j) {++c;++i;}
                change+=weights[level]*(2*(100*current[j]-expected[j])*c+100*c*c);
            }
            int max_overlap=fixed_max;
            for(int b=0;b<10;++b) if(b!=seat) {
                int overlap=__builtin_popcountll(p[bank[k]]&p[bank[selected[b]]]);
                int excess=std::max(0,overlap-1);
                change+=180*excess*excess;
                max_overlap=std::max(max_overlap,overlap);
            }
            return change+350*max_overlap*max_overlap;
        };
        int best=old,lowest=cost(old);
        for(int k=0;k<static_cast<int>(bank.size());++k) if(!occupied[k]) {
            int value=cost(k);
            if(value<lowest) {lowest=value;best=k;}
        }
        occupied[old]=false; occupied[best]=true;
        for(int j:features[best]) ++current[j];
        selected[seat]=best;
    }
    for(int& k:selected) k=bank[k];
    return selected;
}

inline std::vector<Picks> make(const Pool& pool,const Pool& hist,Mask seed) {
    if(pool.size()<10 || hist.size()!=156) throw std::invalid_argument("portfolio input dimensions");
    std::vector<Six> tickets;
    tickets.reserve(pool.size());
    for(auto m:pool) tickets.push_back(decode(m));
    return {column_pairs(pool,tickets,hist,Rng(seed^0x23b7871ULL)),
            race(pool,hist,Rng(seed^0x313efa7ULL)),
            multiscale(pool,tickets,Rng(seed^0x875915fULL))};
}
}
