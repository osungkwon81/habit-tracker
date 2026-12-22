#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

namespace directbatch {
using Mask = std::uint64_t;
using Batch = std::vector<Mask>;
using Rng = std::mt19937_64;
constexpr int balls = 45;

inline Mask bit(int n) { return Mask{1} << n; }

inline int draw(Rng& rng, int size) {
    return std::uniform_int_distribution<int>(0, size-1)(rng);
}

inline std::array<int, balls> permutation(Rng& rng) {
    std::array<int, balls> p{};
    std::iota(p.begin(),p.end(),0);
    std::shuffle(p.begin(),p.end(),rng);
    return p;
}

inline Batch cyclic(Rng rng) {
    const auto p = permutation(rng);
    Batch result;
    for (int i=0; i<10; ++i) {
        Mask m=0;
        for (int offset : {0,1,4,10,12,17})
            m |= bit(p[(i*balls/10+offset)%balls]);
        result.push_back(m);
    }
    return result;
}

inline Batch core(Rng rng) {
    const auto p = permutation(rng);
    Mask seven=0;
    for (int i=0; i<7; ++i) seven |= bit(p[i]);
    Batch result;
    for (int i=0; i<7; ++i) result.push_back(seven ^ bit(p[i]));
    for (int j=0; j<3; ++j) {
        Mask hedge=bit(p[2*j]) | bit(p[2*j+1]);
        for (int i=0; i<4; ++i) hedge |= bit(p[7+4*j+i]);
        result.push_back(hedge);
    }
    return result;
}

inline Batch grid(Rng rng) {
    const auto p=permutation(rng);
    Batch result;
    for (int i=0; i<10; ++i) {
        Mask m=0;
        int slope=i==9 ? 2 : 1, offset=i%9;
        for (int row=0; row<5; ++row) m |= bit(p[9*row+(offset+slope*row)%9]);
        int extra_row=i%5, extra_col=(offset+slope*extra_row+4)%9;
        m |= bit(p[9*extra_row+extra_col]);
        result.push_back(m);
    }
    return result;
}

inline Batch exchange(const Batch& history,Rng rng) {
    Batch shuffled(history);
    std::shuffle(shuffled.begin(),shuffled.end(),rng);
    Batch picks;
    for (Mask m : shuffled) {
        if (std::find(picks.begin(),picks.end(),m)==picks.end()) picks.push_back(m);
        if (picks.size()==10) break;
    }
    while (picks.size()<10) {
        auto p=permutation(rng);
        Mask m=0;
        for (int j=0; j<6; ++j) m |= bit(p[j]);
        if (std::find(picks.begin(),picks.end(),m)==picks.end()) picks.push_back(m);
    }
    std::array<int,balls> uses{};
    std::array<std::array<int,balls>,balls> pairs{};
    for (Mask m : picks) {
        for (Mask x=m; x; x&=x-1) {
            int a=__builtin_ctzll(x);
            ++uses[a];
            for (Mask y=m^bit(a); y; y&=y-1) ++pairs[a][__builtin_ctzll(y)];
        }
    }
    for (int step=0; step<1500; ++step) {
        int seat=draw(rng,10), rank=draw(rng,6), add=draw(rng,balls);
        Mask ticket=picks[seat], x=ticket;
        if (ticket&bit(add)) continue;
        while (rank--) x&=x-1;
        int drop=__builtin_ctzll(x);
        Mask kept=ticket^bit(drop), candidate=kept | bit(add);
        int delta=uses[add]-(uses[drop]-1);
        for (Mask y=kept; y; y&=y-1) {
            int b=__builtin_ctzll(y);
            delta+=5*(pairs[add][b]-(pairs[drop][b]-1));
        }
        if (delta>=0 || std::find(picks.begin(),picks.end(),candidate)!=picks.end()) continue;
        --uses[drop];
        ++uses[add];
        for (Mask y=kept; y; y&=y-1) {
            int b=__builtin_ctzll(y);
            --pairs[drop][b]; --pairs[b][drop];
            ++pairs[add][b]; ++pairs[b][add];
        }
        picks[seat]=candidate;
    }
    return picks;
}

inline Batch posterior(const Batch& history,Rng rng) {
    std::array<std::array<int,balls>,6> counts{};
    for (int t=0; t<156; ++t)
        for (Mask m=history[history.size()-156+t]; m; m&=m-1)
            ++counts[t/26][__builtin_ctzll(m)];
    Batch result;
    while (result.size()<10) {
        const auto& block=counts[draw(rng,6)];
        std::array<double,balls> weights{};
        for (int b=0; b<balls; ++b)
            weights[b]=std::gamma_distribution<double>(1.+block[b],1.)(rng);
        Mask m=0;
        for (int slot=0; slot<6; ++slot) {
            int b=std::discrete_distribution<int>(weights.begin(),weights.end())(rng);
            m |= bit(b);
            weights[b]=0.;
        }
        if (std::find(result.begin(),result.end(),m)==result.end()) result.push_back(m);
    }
    return result;
}

inline std::vector<Batch> make(const Batch& history,std::uint64_t seed) {
    if (history.size()<156) throw std::invalid_argument("156 past draws required");
    return {cyclic(Rng(seed^0x9d1163ULL)),core(Rng(seed^0xad1769ULL)),
            grid(Rng(seed^0xbd1771ULL)),exchange(history,Rng(seed^0xcd1777ULL)),
            posterior(history,Rng(seed^0xdd177bULL))};
}
}
