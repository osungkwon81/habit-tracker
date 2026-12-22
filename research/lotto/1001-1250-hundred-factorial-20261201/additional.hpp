#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <unordered_set>
#include <vector>

namespace hsource {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Rng = std::mt19937_64;
constexpr int total = 12000;
constexpr Mask universe = (Mask{1}<<45)-1;

struct Labels {
    std::array<Mask,45> bits{};
    int size=0;
    explicit Labels(Mask m) {
        while(m) { bits[size++]=m&-m; m&=m-1; }
    }
    Mask pick(int n,Rng& rng) const {
        if(n>size) throw std::invalid_argument("insufficient balls in group");
        Mask out=0;
        std::uniform_int_distribution<int> choice(0,size-1);
        while(n>0) {
            Mask bit=bits[choice(rng)];
            if(!(out&bit)) {out|=bit;--n;}
        }
        return out;
    }
};

template<class Next>
inline Pool generate(Next next,const char* reason) {
    Pool result;
    result.reserve(total);
    std::unordered_set<Mask> used;
    used.reserve(total*2);
    for(int i=0;i<total*200 && result.size()<total;++i) {
        Mask m=next(static_cast<int>(result.size()));
        if(m && used.insert(m).second) result.push_back(m);
    }
    if(result.size()!=total) throw std::runtime_error(reason);
    return result;
}

inline std::vector<Pool> make(const Pool& hist,Mask focus,Mask seed) {
    if(hist.size()!=156 || (focus&~universe) || __builtin_popcountll(focus)!=15)
        throw std::invalid_argument("expected 156 draws and 15 focus balls");
    for(Mask m:hist) if((m&~universe) || __builtin_popcountll(m)!=6)
        throw std::invalid_argument("invalid historical draw");
    Rng mix_rng(seed^0xa7f9bc386ULL),panel_rng(seed^0xd9da62b85ULL),
        near_rng(seed^0x9a576fc12ULL),far_rng(seed^0xbc44446e4ULL);
    const Labels in(focus),outside(universe^focus);
    std::vector<Pool> sources;
    sources.reserve(4);
    sources.push_back(generate([&](int i){
        int hits=i%10==0 ? 5 : 0;
        Mask left=in.pick(hits,mix_rng);
        return left | outside.pick(6-hits,mix_rng);
    },"mix05 exhausted the proposal budget"));

    std::array<int,45> order{};
    std::iota(order.begin(),order.end(),0);
    std::shuffle(order.begin(),order.end(),panel_rng);
    std::array<Mask,3> bins{};
    for(int i=0;i<45;++i) bins[i/15]|=Mask{1}<<order[i];
    std::array<Labels,3> groups{Labels(bins[0]),Labels(bins[1]),Labels(bins[2])};
    sources.push_back(generate([&](int){
        Mask ticket=0;
        for(const auto& group:groups) ticket|=group.pick(2,panel_rng);
        return ticket;
    },"panel222 exhausted the proposal budget"));

    std::vector<Labels> parents,others;
    parents.reserve(hist.size()); others.reserve(hist.size());
    for(Mask m:hist) {parents.emplace_back(m);others.emplace_back(universe^m);}
    std::uniform_int_distribution<int> parent(0,static_cast<int>(hist.size())-1);
    sources.push_back(generate([&](int){
        int id=parent(near_rng);
        Mask drop=parents[id].pick(2,near_rng);
        Mask add=others[id].pick(2,near_rng);
        return (hist[id]^drop)|add;
    },"historical neighbour source could not produce 12000 distinct games"));

    const Labels all(universe);
    sources.push_back(generate([&](int){
        Mask m=all.pick(6,far_rng);
        for(int i=117;i<156;++i) if(__builtin_popcountll(m&hist[i])>2) return Mask{0};
        return m;
    },"recent exclusion source could not produce 12000 distinct games"));
    return sources;
}
}
