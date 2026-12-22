#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <unordered_set>
#include <vector>

namespace finalsource {
namespace detail {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Rng = std::mt19937_64;
using HistoryEdges = std::array<std::vector<Mask>, 3>;
using Seen = std::unordered_set<Mask>;
constexpr Mask universe = (Mask{1} << 45) - 1;
constexpr int pool_size = 12000;

inline int uniform_index(Rng& rng, unsigned bound) {
    const auto cutoff = (Mask{0} - bound) % bound;
    auto x = rng();
    while (x < cutoff) x = rng();
    return static_cast<int>(x % bound);
}

struct Panel {
    std::array<Mask, 15> inside{};
    std::array<Mask, 30> outside{};
    explicit Panel(Mask members) {
        if ((members & ~universe) || __builtin_popcountll(members) != 15)
            throw std::invalid_argument("raw source needs fifteen distinct focus balls 1..45");
        int in = 0, out = 0;
        for (int i = 0; i < 45; ++i) {
            const Mask bit = Mask{1} << i;
            if (members & bit) inside[in++] = bit;
            else outside[out++] = bit;
        }
    }
};

template<std::size_t N>
inline Mask choose(const std::array<Mask,N>& labels, int k, Rng& rng) {
    Mask mask = 0;
    while (k > 0) {
        Mask bit = labels[uniform_index(rng, N)];
        if (!(mask & bit)) { mask |= bit; --k; }
    }
    return mask;
}

// Each subpanel produces a uniform combination without ordering the selected balls.
inline Mask ticket(const Panel& panel, int focus_count, Rng& rng) {
    Mask inside = choose(panel.inside, focus_count, rng);
    return inside | choose(panel.outside, 6-focus_count, rng);
}

template<class Next>
inline Pool unique_by_slot(Next next) {
    Pool result;
    result.reserve(pool_size);
    Seen seen;
    seen.reserve(pool_size*2);
    while (static_cast<int>(result.size()) < pool_size) {
        Mask m = next(static_cast<int>(result.size()));
        if (seen.insert(m).second) result.push_back(m);
    }
    return result;
}

inline Panel top_panel(const std::array<int,45>& scores) {
    std::array<int,45> order{};
    std::iota(order.begin(), order.end(), 0);
    std::partial_sort(order.begin(), order.begin()+15, order.end(), [&](int a, int b) {
        return scores[a] != scores[b] ? scores[a] > scores[b] : a < b;
    });
    Mask mask = 0;
    for (int i = 0; i < 15; ++i) mask |= Mask{1} << order[i];
    return Panel(mask);
}

inline std::array<Panel,3> panels(const Pool& history) {
    std::array<int,45> hot{}, gap{}, rising{};
    gap.fill(156);
    for (int t = 0; t < 156; ++t) {
        Mask m = history[t];
        while (m) {
            int b = __builtin_ctzll(m);
            m &= m-1;
            gap[b] = 155-t;
            if (t >= 130) { ++hot[b]; ++rising[b]; }
            else if (t >= 104) --rising[b];
        }
    }
    return {top_panel(hot), top_panel(gap), top_panel(rising)};
}

inline HistoryEdges block_edges(const Pool& history) {
    HistoryEdges edges;
    for (auto& block : edges) block.reserve(780);
    for (int t = 0; t < 156; ++t) {
        auto& block = edges[t/52];
        for (Mask a = history[t]; a; a &= a-1) {
            for (Mask b = a & (a-1); b; b &= b-1)
                block.push_back((a & (Mask{0}-a)) | (b & (Mask{0}-b)));
        }
    }
    return edges;
}

inline Pool paired(const Pool& history, Rng& rng) {
    auto edges = block_edges(history);
    Pool result;
    result.reserve(pool_size);
    Seen seen;
    seen.reserve(2*pool_size);
    for (int attempt = 0; attempt < 100*pool_size && result.size() < pool_size; ++attempt) {
        Mask first = edges[0][uniform_index(rng,780)];
        Mask second = edges[1][uniform_index(rng,780)];
        if (first & second) continue;
        Mask third = edges[2][uniform_index(rng,780)];
        if ((first | second) & third) continue;
        Mask m = first | second | third;
        if (seen.insert(m).second) result.push_back(m);
    }
    if (result.size() == pool_size) return result;

    // For a degenerate input, exhaust the legal edges rather than changing the source constraint.
    for (auto& block : edges) {
        std::sort(block.begin(),block.end());
        block.erase(std::unique(block.begin(),block.end()),block.end());
    }
    for (Mask a : edges[0]) for (Mask b : edges[1]) {
        if (a & b) continue;
        for (Mask c : edges[2]) {
            if ((a|b) & c) continue;
            Mask m = a|b|c;
            if (seen.insert(m).second) result.push_back(m);
            if (result.size() == pool_size) return result;
        }
    }
    throw std::invalid_argument("three historical pair blocks cannot form 12000 distinct tickets");
}
}  // namespace detail

inline std::vector<std::vector<std::uint64_t>> make(const std::vector<std::uint64_t>& hist,
                                                     std::uint64_t focus, std::uint64_t seed) {
    using namespace detail;
    if (hist.size() != 156) throw std::invalid_argument("four raw sources require 156 past draws");
    for (auto m : hist)
        if ((m & ~universe) || __builtin_popcountll(m)!=6)
            throw std::invalid_argument("past draw needs six distinct balls 1..45");
    const Panel given(focus);
    const auto groups = panels(hist);
    Rng quota(seed^0x3b1a913f462a72b1ULL), hedge(seed^0x5e777fb9c330f1b7ULL);
    Rng divergent(seed^0xcd1ed3d96a0e57c3ULL), cross(seed^0xa27c1f4b903df101ULL);
    std::vector<Pool> result;
    result.reserve(4);
    result.push_back(unique_by_slot([&](int) { return ticket(given,3,quota); }));
    result.push_back(unique_by_slot([&](int slot) { return ticket(given,slot%2==0 ? 2 : 5,hedge); }));
    result.push_back(unique_by_slot([&](int slot) { return ticket(groups[slot%3],4,divergent); }));
    result.push_back(paired(hist,cross));
    return result;
}
}  // namespace finalsource
