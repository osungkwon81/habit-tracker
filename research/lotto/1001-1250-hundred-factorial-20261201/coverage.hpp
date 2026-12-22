#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <numeric>
#include <random>
#include <stdexcept>
#include <utility>
#include <vector>

namespace hcover {
namespace detail {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Slots = std::vector<int>;
using Rng = std::mt19937_64;

inline int bounded(Rng& rng, int n) {
    return std::uniform_int_distribution<int>(0,n-1)(rng);
}

inline Slots sample(int n, int k, Rng& rng) {
    Slots order(n);
    std::iota(order.begin(),order.end(),0);
    for (int i=0;i<k;++i) std::swap(order[i],order[i+bounded(rng,n-i)]);
    order.resize(k);
    return order;
}

inline Slots cover4(const Pool& pool) {
    constexpr int types=148995;
    std::array<std::array<int,5>,46> choose{};
    for (int n=0;n<=45;++n) {
        choose[n][0]=1;
        for (int k=1;k<=std::min(n,4);++k) choose[n][k]=choose[n-1][k]+choose[n-1][k-1];
    }
    std::vector<int> counts(types);
    std::vector<std::array<int,15>> subsets(pool.size());
    for (int i=0;i<static_cast<int>(pool.size());++i) {
        std::array<int,6> b{};
        auto m=pool[i];
        for (int& n:b) { n=__builtin_ctzll(m); m&=m-1; }
        int t=0;
        for (int l=3;l<6;++l) for (int k=2;k<l;++k) for (int j=1;j<k;++j) {
            const int prefix=choose[b[l]][4]+choose[b[k]][3]+choose[b[j]][2];
            for (int a=0;a<j;++a) {
                const int id=prefix+b[a];
                subsets[i][t++]=id;
                ++counts[id];
            }
        }
    }
    std::vector<std::pair<int,int>> heap;
    heap.reserve(pool.size());
    auto gain=[&](int index) {
        int total=0;
        for (int id:subsets[index]) total+=counts[id];
        return total;
    };
    for (int i=0;i<static_cast<int>(pool.size());++i) heap.emplace_back(gain(i),-i);
    std::make_heap(heap.begin(),heap.end());
    Slots result;
    while (result.size()<10) {
        std::pop_heap(heap.begin(),heap.end());
        auto [upper,negative]=heap.back();
        heap.pop_back();
        int i=-negative;
        int current=gain(i);
        // Only decrease upper bounds. An unchanged heap maximum certifies the greedy choice.
        if (current<upper) {
            heap.emplace_back(current,negative);
            std::push_heap(heap.begin(),heap.end());
        } else {
            result.push_back(i);
            for (int id:subsets[i]) counts[id]=0;
        }
    }
    return result;
}

inline Slots entropy_board(const Pool& pool, Rng& rng) {
    constexpr int draws=128;
    auto bank=sample(static_cast<int>(pool.size()),256,rng);
    std::array<Mask,draws> outcomes{};
    for (auto& m:outcomes)
        while (__builtin_popcountll(m)<6) m|=Mask{1}<<bounded(rng,45);
    std::vector<std::vector<int>> matches(bank.size());
    for (int i=0;i<static_cast<int>(bank.size());++i)
        for (int j=0;j<draws;++j)
            if (__builtin_popcountll(pool[bank[i]]&outcomes[j])>=3) matches[i].push_back(j);
    std::array<double,draws+1> nlogn{};
    for (int i=1;i<=draws;++i) nlogn[i]=i*std::log2(i);
    std::array<int,draws> group{};
    std::array<int,1024> sizes{},positive{};
    sizes[0]=draws;
    std::vector<bool> used(bank.size());
    Slots picks;
    for (int k=0;k<10;++k) {
        double best_gain=-1;
        int best=-1;
        for (int i=0;i<static_cast<int>(bank.size());++i) {
            if (used[i]) continue;
            std::array<int,draws> touched;
            int nt=0;
            for (int j:matches[i]) {
                int g=group[j];
                if (positive[g]++==0) touched[nt++]=g;
            }
            double gain=0;
            for (int u=0;u<nt;++u) {
                int g=touched[u], yes=positive[g], n=sizes[g];
                gain+=nlogn[n]-nlogn[yes]-nlogn[n-yes];
                positive[g]=0;
            }
            if (gain>best_gain+1e-10) { best=i; best_gain=gain; }
        }
        used[best]=true;
        picks.push_back(bank[best]);
        for (int j:matches[best]) {
            --sizes[group[j]];
            group[j]|=1<<k;
            ++sizes[group[j]];
        }
    }
    return picks;
}

inline Slots disjoint_partition(const Pool& pool,Rng& rng) {
    const auto balls=sample(45,45,rng);
    std::array<Mask,3> panels{};
    for (int j=0;j<45;++j) panels[j/15]|=Mask{1}<<balls[j];
    const int target[10][3]={
        {6,0,0},{0,6,0},{0,0,6},{4,2,0},{0,4,2},{2,0,4},{4,0,2},{2,4,0},{0,2,4},{2,2,2}
    };
    std::vector<std::array<int,3>> counts(pool.size());
    for (int i=0;i<static_cast<int>(pool.size());++i)
        for (int g=0;g<3;++g) counts[i][g]=__builtin_popcountll(pool[i]&panels[g]);
    Slots picks;
    std::vector<bool> used(pool.size());
    Mask seen=0;
    for (const auto& goal:target) {
        int best=-1, best_value=-1000;
        for (int i=0;i<static_cast<int>(pool.size());++i) {
            if (used[i]) continue;
            int deviation=0;
            for (int g=0;g<3;++g) deviation+=std::abs(goal[g]-counts[i][g]);
            int value=__builtin_popcountll(pool[i]&~seen)-7*deviation;
            if (value>best_value) {best=i; best_value=value;}
        }
        picks.push_back(best);
        used[best]=true;
        seen|=pool[best];
    }
    return picks;
}

constexpr int flags=9*7*7*7;
using Feature=std::array<int,4>;

inline Feature feature(Mask game, Mask last) {
    int sum=0,odds=0,endings=0;
    for (auto m=game;m;m&=m-1) {
        int ball=1+__builtin_ctzll(m);
        sum+=ball;
        odds+=ball%2;
        endings|=1<<(ball%10);
    }
    return {sum/30,odds,__builtin_popcount(static_cast<unsigned>(endings)),__builtin_popcountll(game&last)};
}

inline Slots compress_bits(const Pool& pool,const Pool& history) {
    constexpr int blocks=3;
    const Feature categories{9,7,7,7};
    std::array<std::array<std::array<int,9>,4>,blocks> counts{};
    std::array<int,blocks> sizes{};
    for (int t=1;t<156;++t) {
        auto f=feature(history[t],history[t-1]);
        int block=t/52;
        ++sizes[block];
        for (int k=0;k<4;++k) ++counts[block][k][f[k]];
    }
    std::array<std::array<std::array<double,9>,4>,blocks> bits{};
    for (int b=0;b<blocks;++b) for (int k=0;k<4;++k) for (int v=0;v<categories[k];++v)
        bits[b][k][v]=std::log2(double(sizes[b]+categories[k])/(counts[b][k][v]+1));
    std::array<int,flags> frequencies{},first{},tail{};
    std::array<double,flags> lengths{};
    Slots patterns,next(pool.size(),-1);
    for (int i=0;i<static_cast<int>(pool.size());++i) {
        auto f=feature(pool[i],history.back());
        int id=((f[0]*7+f[1])*7+f[2])*7+f[3];
        if (frequencies[id]++==0) {
            first[id]=i;
            patterns.push_back(id);
            for (const auto& block:bits) {
                double length=0;
                for (int k=0;k<4;++k) length+=block[k][f[k]];
                lengths[id]=std::max(lengths[id],length);
            }
        } else next[tail[id]]=i;
        tail[id]=i;
    }
    std::sort(patterns.begin(),patterns.end(),[&](int i,int j) {
        return lengths[i]!=lengths[j] ? lengths[i]<lengths[j] : i<j;
    });
    Slots result;
    int position=0;
    for (int id:patterns) {
        for (int i=first[id];i!=-1;i=next[i],++position) {
            int target=(2*static_cast<int>(result.size())+1)*static_cast<int>(pool.size())/20;
            if (position==target) result.push_back(i);
            if (result.size()==10) return result;
        }
    }
    throw std::logic_error("failed to fill code-length deciles");
}
} // namespace detail

inline std::vector<std::vector<int>> make(const std::vector<std::uint64_t>& pool,
                                          const std::vector<std::uint64_t>& hist,std::uint64_t seed) {
    if (pool.size()!=12000 || hist.size()!=156) throw std::invalid_argument("coverage requires 12000 games and 156 historical draws");
    detail::Rng board(seed^0x9c741facdd10ULL), partition(seed^0xab471fd10bdULL);
    return {detail::cover4(pool),detail::entropy_board(pool,board),detail::disjoint_partition(pool,partition),
            detail::compress_bits(pool,hist)};
}
} // namespace hcover
