#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <utility>
#include <vector>

namespace hevidence {
using Mask = std::uint64_t;
using Masks = std::vector<Mask>;
using Picks = std::vector<int>;
using Rng = std::mt19937_64;
constexpr double fair = 6.0/45.0;

inline Picks shortlist(int size, int limit, Rng& rng) {
    Picks ids(size);
    std::iota(ids.begin(),ids.end(),0);
    const int count=std::min(limit,size);
    for(int i=0;i<count;++i) {
        const int j=std::uniform_int_distribution<int>(i,size-1)(rng);
        std::swap(ids[i],ids[j]);
    }
    ids.resize(count);
    return ids;
}

inline std::array<double,45> rates(const Masks& h,int end) {
    std::array<double,45> result{};
    result.fill(4.0);
    for(int i=0;i<end;++i)
        for(Mask bits=h[i];bits;bits&=bits-1) ++result[__builtin_ctzll(bits)];
    for(auto& value:result) value/=(end+30.);
    return result;
}

inline double lag_effect(const Masks& h,int lag,int end) {
    if(lag==0) return 0.;
    int same=0;
    for(int i=lag;i<end;++i) same+=__builtin_popcountll(h[i]&h[i-lag]);
    const int times=end-lag;
    const double on=(same+4.)/(6*times+30.);
    const double off=(6*times-same+4.)/(39*times+30.);
    return on-off;
}

inline double forecast(double base, double effect, Mask earlier, int ball) {
    const double member=double((earlier>>ball)&1);
    return std::clamp(base+effect*(member-fair),0.005,0.95);
}

inline Picks calendar(const Masks& p,const Masks& h,Rng& rng) {
    const auto train=rates(h,104);
    int lag=0;
    double best_loss=std::numeric_limits<double>::infinity();
    for(int option:{0,4,13,26,52}) {
        const double effect=lag_effect(h,option,104);
        double loss=0;
        for(int t=104;t<156;++t) {
            const Mask input=option?h[t-option]:0;
            for(int b=0;b<45;++b) {
                const double error=forecast(train[b],effect,input,b)-double((h[t]>>b)&1);
                loss+=error*error;
            }
        }
        if(loss<best_loss) {best_loss=loss;lag=option;}
    }
    auto prior=rates(h,156);
    const double effect=lag_effect(h,lag,156);
    const Mask current=lag?h[156-lag]:0;
    for(int b=0;b<45;++b) prior[b]=forecast(prior[b],effect,current,b);
    auto ids=shortlist(static_cast<int>(p.size()),1536,rng);
    std::vector<int> scores(ids.size());
    for(size_t i=0;i<ids.size();++i)
        for(Mask bits=p[ids[i]];bits;bits&=bits-1)
            scores[i]+=static_cast<int>(std::lround(4096.*prior[__builtin_ctzll(bits)]));
    Picks selected;
    for(int s=0;s<10;++s) {
        const auto best=std::max_element(scores.begin(),scores.end());
        const int choice=ids[best-scores.begin()];
        selected.push_back(choice);
        *best=-100000000;
        for(size_t i=0;i<ids.size();++i)
            scores[i]-=128*__builtin_popcountll(p[choice]&p[ids[i]]);
    }
    return selected;
}

inline Picks jackknife(const Masks& p,const Masks& h,Rng& rng) {
    auto ids=shortlist(static_cast<int>(p.size()),768,rng);
    std::vector<int> order(ids.size());
    std::iota(order.begin(),order.end(),0);
    std::vector<std::array<int,4>> keys(ids.size());
    constexpr int gain[7]={0,0,0,1,4,10,20};
    for(size_t i=0;i<ids.size();++i) {
        std::array<int,6> block{};
        const Mask ticket=p[ids[i]];
        for(int b=0;b<6;++b)
            for(int j=26*b;j<26*(b+1);++j)
                block[b]+=gain[__builtin_popcountll(ticket&h[j])];
        std::sort(block.begin(),block.end());
        const int sum=std::accumulate(block.begin(),block.end(),0);
        const int squares=std::inner_product(block.begin(),block.end(),block.begin(),0);
        keys[i]={sum-block[5],sum-block[4],-(6*squares-sum*sum),sum};
    }
    std::partial_sort(order.begin(),order.begin()+10,order.end(),[&](int a,int b){
        return keys[a]!=keys[b]?keys[a]>keys[b]:a<b;
    });
    Picks result;
    for(int i=0;i<10;++i) result.push_back(ids[order[i]]);
    return result;
}

using Shape = std::array<int,5>;
inline Shape features(Mask m) {
    std::array<int,6> balls;
    for(auto& b:balls) {b=__builtin_ctzll(m);m&=m-1;}
    int largest=0,adjacent=0;
    for(int i=1;i<6;++i) {
        int gap=balls[i]-balls[i-1];
        largest=std::max(largest,gap);
        adjacent+=gap==1;
    }
    return {balls[1]/6,(balls[2]+balls[3])/12,balls[4]/6,largest/4,adjacent};
}

inline int trajectory(const std::array<Shape,156>& shape,int end) {
    int previous[4]={0,1000,1000,1000};
    for(int q=0;q<3;++q) {
        int current[4]={1000,1000,1000,1000};
        for(int t=0;t<3;++t) {
            int dist=0;
            for(int k=0;k<5;++k) dist+=std::abs(shape[153+q][k]-shape[end-2+t][k]);
            current[t+1]=dist+std::min({previous[t],previous[t+1],current[t]});
        }
        std::copy(current,current+4,previous);
    }
    return previous[3];
}

inline Picks neighbours(const Masks& p,const Masks& h,Rng& rng) {
    std::array<Shape,156> shape{};
    std::transform(h.begin(),h.end(),shape.begin(),features);
    std::vector<std::pair<int,int>> distances;
    // The donor trajectory and its successor both finish before the query trajectory.
    for(int t=2;t<=151;++t) distances.emplace_back(trajectory(shape,t),-t);
    std::partial_sort(distances.begin(),distances.begin()+18,distances.end());
    const double bandwidth=std::max(1,distances[17].first);
    std::array<double,45> logp{};
    logp.fill(8.*fair);
    double total=8;
    for(int i=0;i<18;++i) {
        const double weight=std::exp(-distances[i].first/bandwidth);
        total+=weight;
        for(Mask bits=h[1-distances[i].second];bits;bits&=bits-1)
            logp[__builtin_ctzll(bits)]+=weight;
    }
    for(auto& x:logp) x=std::log(x/total/fair);
    auto ids=shortlist(static_cast<int>(p.size()),2048,rng);
    std::vector<std::pair<double,int>> order;
    order.reserve(ids.size());
    for(int id:ids) {
        double logweight=0;
        for(Mask bits=p[id];bits;bits&=bits-1) logweight+=logp[__builtin_ctzll(bits)];
        const double u=((rng()>>12)+0.5)/4503599627370496.;
        order.emplace_back(std::log(-std::log(u))-0.5*logweight,id);
    }
    std::partial_sort(order.begin(),order.begin()+10,order.end());
    Picks result;
    for(int i=0;i<10;++i) result.push_back(order[i].second);
    return result;
}

inline std::vector<Picks> make(const Masks& pool,const Masks& hist,Mask seed) {
    if(pool.size()<10 || hist.size()!=156)
        throw std::invalid_argument("evidence selectors require ten candidates and 156 historical draws");
    Rng a(seed^0x10a39cb5ULL), b(seed^0x61002477ULL), c(seed^0x8291a63bULL);
    return {calendar(pool,hist,a),jackknife(pool,hist,b),neighbours(pool,hist,c)};
}
} // namespace hevidence
