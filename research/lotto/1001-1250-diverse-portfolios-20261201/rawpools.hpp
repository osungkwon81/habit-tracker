#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <unordered_set>
#include <vector>

namespace rawbatch {
namespace detail {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Rng = std::mt19937_64;
constexpr int batch_size = 12000;
constexpr Mask universe = (Mask{1} << 45) - 1;

inline int index(Rng& rng, int count) {
    return std::uniform_int_distribution<int>(0,count-1)(rng);
}

inline Mask sample(Rng& rng, int n, int k) {
    Mask result = 0;
    for (int i = 0; i < k; ++i) {
        Mask bit;
        do { bit = Mask{1} << index(rng,n); } while (result & bit);
        result |= bit;
    }
    return result;
}

inline std::array<int,45> permutation(Rng& rng) {
    std::array<int,45> p;
    std::iota(p.begin(),p.end(),0);
    for (int left = 45; left > 1; --left) std::swap(p[left-1],p[index(rng,left)]);
    return p;
}

inline Mask relabel(Mask positions, const std::array<int,45>& labels) {
    Mask m = 0;
    for (; positions; positions &= positions-1) m |= Mask{1} << labels[__builtin_ctzll(positions)];
    return m;
}

template<class Generator> inline Pool distinct(int count, Generator next) {
    Pool result;
    result.reserve(count);
    std::unordered_set<Mask> seen;
    seen.reserve(count);
    while (static_cast<int>(result.size()) < count) {
        Mask m = next();
        if (seen.insert(m).second) result.push_back(m);
    }
    return result;
}

inline Pool stratified(Rng& rng) {
    std::array<std::array<int,7>,46> choose{};
    for (int n = 0; n <= 45; ++n) {
        choose[n][0] = 1;
        for (int k = 1; k <= std::min(n,6); ++k) choose[n][k] = choose[n-1][k]+choose[n-1][k-1];
    }
    auto labels = permutation(rng);
    Pool result;
    result.reserve(batch_size);
    for (int s = 0; s < batch_size; ++s) {
        int low = static_cast<int>(std::int64_t(s)*choose[45][6]/batch_size);
        int high = static_cast<int>(std::int64_t(s+1)*choose[45][6]/batch_size);
        int rank = low + index(rng,high-low);
        Mask m = 0;
        int x = 44;
        for (int k = 6; k > 0; --k) {
            while (choose[x][k] > rank) --x;
            rank -= choose[x][k];
            m |= Mask{1} << labels[x--];
        }
        result.push_back(m);
    }
    return result;
}

inline Pool clusters(Rng& rng) {
    Pool centres = distinct(12,[&] { return sample(rng,45,6); });
    std::unordered_set<Mask> seen;
    seen.reserve(batch_size);
    Pool result;
    result.reserve(batch_size);
    for (Mask centre : centres) {
        std::array<int,45> inside{}, outside{};
        int n_in = 0, n_out = 0;
        for (int n = 0; n < 45; ++n) {
            if (centre & (Mask{1}<<n)) inside[n_in++] = n;
            else outside[n_out++] = n;
        }
        int count = 0;
        while (count < 1000) {
            Mask removed = relabel(sample(rng,n_in,2),inside);
            Mask added = relabel(sample(rng,n_out,2),outside);
            Mask m = (centre ^ removed) | added;
            if (seen.insert(m).second) {
                result.push_back(m);
                ++count;
            }
        }
    }
    return result;
}

inline Pool crossover(const Pool& history, Rng& rng) {
    std::array<std::array<Mask,20>,156> triplets{};
    for (int i = 0; i < 156; ++i) {
        std::array<Mask,6> bits{};
        Mask m = history[i];
        for (Mask& bit : bits) { bit = m & (0-m); m ^= bit; }
        int t = 0;
        for (int a = 0; a < 4; ++a) for (int b = a+1; b < 5; ++b)
            for (int c = b+1; c < 6; ++c) triplets[i][t++] = bits[a]|bits[b]|bits[c];
    }
    return distinct(batch_size,[&] {
        for (;;) {
            int a = 104+index(rng,52), b = index(rng,155);
            if (b >= a) ++b;
            Mask lhs = triplets[a][index(rng,20)], rhs = triplets[b][index(rng,20)];
            if (!(lhs & rhs)) return lhs|rhs;
        }
    });
}
} // namespace detail

inline std::vector<std::vector<std::uint64_t>> make(const std::vector<std::uint64_t>& history,
                                                     std::uint64_t seed) {
    using namespace detail;
    if (history.size() != 156) throw std::invalid_argument("raw pools require 156 historical draws");
    for (auto m : history) {
        if ((m & ~universe) || __builtin_popcountll(m) != 6)
            throw std::invalid_argument("raw pools require six historical main numbers");
    }
    Rng uniform_rng(seed^0x8e573f7061ba2d09ULL), strata_rng(seed^0xa4f8d29703144bcbULL);
    Rng cluster_rng(seed^0xf7384a988de76249ULL), cross_rng(seed^0x0cf54e5bec9810ddULL);
    Rng subspace_rng(seed^0x548f36e7853f1ab5ULL);
    std::vector<Pool> result;
    result.reserve(5);
    result.push_back(distinct(batch_size,[&] { return sample(uniform_rng,45,6); }));
    result.push_back(stratified(strata_rng));
    result.push_back(clusters(cluster_rng));
    result.push_back(crossover(history,cross_rng));
    auto labels = permutation(subspace_rng);
    result.push_back(distinct(batch_size,[&] { return relabel(sample(subspace_rng,22,6),labels); }));
    return result;
}
} // namespace rawbatch
