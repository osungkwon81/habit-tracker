#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <deque>
#include <numeric>
#include <random>
#include <stdexcept>
#include <utility>
#include <vector>

namespace finalpolicy {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Rng = std::mt19937_64;

inline int uniform_int(Rng& rng, int high) {
    return std::uniform_int_distribution<int>(0,high-1)(rng);
}

inline std::vector<int> sample(int n,int k,Rng& rng) {
    std::vector<int> order(n);
    std::iota(order.begin(),order.end(),0);
    for (int i=0;i<k;++i) std::swap(order[i],order[i+uniform_int(rng,n-i)]);
    order.resize(k);
    return order;
}

inline Mask transition(Mask core,Rng& rng) {
    if (uniform_int(rng,4)!=0) return core;
    Mask remove,add;
    do { remove=Mask{1}<<uniform_int(rng,45); } while (!(remove&core));
    do { add=Mask{1}<<uniform_int(rng,45); } while (add&core);
    return (core^remove)|add;
}

inline std::vector<int> particle(const Pool& pool,const Pool& hist,Rng& rng) {
    constexpr int n=48;
    std::array<Mask,n> cores{};
    for (auto& core:cores)
        while (__builtin_popcountll(core)<12) core|=Mask{1}<<uniform_int(rng,45);
    std::array<double,n> weights;
    weights.fill(1.);
    std::array<double,7> likelihood{1.};
    for (int i=1;i<=6;++i) likelihood[i]=likelihood[i-1]*1.2;
    for (int t=0;t<static_cast<int>(hist.size());++t) {
        for (int i=0;i<n;++i) {
            cores[i]=transition(cores[i],rng);
            weights[i]*=likelihood[__builtin_popcountll(cores[i]&hist[t])];
        }
        if ((t+1)%6!=0) continue;
        const double step=std::accumulate(weights.begin(),weights.end(),0.)/n;
        const double start=std::generate_canonical<double,52>(rng)*step;
        std::array<Mask,n> resampled{};
        int source=0;
        double upper=weights[0];
        for (int k=0;k<n;++k) {
            double quantile=start+k*step;
            while (source+1<n && upper<=quantile) upper+=weights[++source];
            resampled[k]=cores[source];
        }
        cores=resampled;
        weights.fill(1.);
    }
    std::vector<int> result;
    std::vector<bool> used(pool.size());
    std::vector<int> penalty(pool.size());
    for (int id:sample(n,10,rng)) {
        const Mask core=transition(cores[id],rng);
        const int count=static_cast<int>(pool.size()), start=uniform_int(rng,count);
        int best=-1, score=-100;
        for (int j=0;j<count;++j) {
            int i=start+j;
            if (i>=count) i-=count;
            if (used[i]) continue;
            int value=64*__builtin_popcountll(pool[i]&core)-penalty[i];
            if (value>score) { score=value; best=i; }
        }
        result.push_back(best);
        used[best]=true;
        for (int i=0;i<count;++i) penalty[i]+=__builtin_popcountll(pool[i]&pool[best]);
    }
    return result;
}

inline std::vector<int> committee(const Pool& pool,const Pool& hist,Rng& rng) {
    constexpr int agents=10, block=15;
    const int first=static_cast<int>(hist.size())-agents*block;
    std::array<std::array<int,45>,agents> frequencies{};
    std::array<int,45> totals{};
    for (int a=0;a<agents;++a) {
        for (int t=0;t<block;++t) {
            for (Mask m=hist[first+a*block+t];m;m&=m-1) {
                int b=__builtin_ctzll(m);
                ++totals[b];
                ++frequencies[a][b];
            }
        }
    }
    auto bank=sample(pool.size(),std::min<int>(1500,pool.size()),rng);
    using Ranked=std::pair<int,int>;
    std::array<std::vector<Ranked>,agents> rankings;
    for (const int i:bank) {
        std::array<int,agents> sums{};
        int total=0;
        for (Mask m=pool[i];m;m&=m-1) {
            int b=__builtin_ctzll(m);
            total+=totals[b];
            for (int a=0;a<agents;++a) sums[a]+=frequencies[a][b];
        }
        for (int a=0;a<agents;++a) rankings[a].emplace_back(total-agents*sums[a],i);
    }
    for (auto& list:rankings) {
        auto end=list.begin()+std::min<int>(32,list.size());
        std::partial_sort(list.begin(),end,list.end());
        list.erase(end,list.end());
    }
    // A ticket chooses the block that best explains its joint appearances, separately from specialist scores.
    auto preference=[&](int i,int a) {
        int triples=0,pairs=0;
        for (int t=0;t<block;++t) {
            int k=__builtin_popcountll(pool[i]&hist[first+a*block+t]);
            pairs+=(k*(k-1))/2;
            triples+=(k*(k-1)*(k-2))/6;
        }
        return std::array<int,3>{triples,pairs,-a};
    };
    std::array<int,agents> next{};
    std::deque<int> free;
    for (int a=0;a<agents;++a) free.push_back(a);
    std::vector<int> owners(pool.size(),-1), result(agents,-1);
    while (!free.empty()) {
        const int a=free.front();
        free.pop_front();
        if (next[a]==static_cast<int>(rankings[a].size())) throw std::logic_error("unmatched specialist");
        const int i=rankings[a][next[a]++].second, old=owners[i];
        if (old<0 || preference(i,a)>preference(i,old)) {
            if (old>=0) free.push_back(old);
            owners[i]=a;
            result[a]=i;
        } else {
            free.push_back(a);
        }
    }
    return result;
}

inline std::vector<std::vector<int>> make(const Pool& pool,const Pool& hist,Mask seed) {
    if (pool.size()<10 || hist.size()!=156) throw std::invalid_argument("unexpected policy input size");
    Rng core_rng(seed^0x79e73b2cbfd98411ULL), draft_rng(seed^0x0b4a68f32d75ac91ULL);
    return {particle(pool,hist,core_rng), committee(pool,hist,draft_rng)};
}
} // namespace finalpolicy
