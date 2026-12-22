#pragma once

#include <array>
#include <cmath>
#include <cstdint>
#include <random>
#include <stdexcept>
#include <vector>

namespace rb {

using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
struct Design { int h1, h2, parts; };

namespace detail {

inline int choose(int n, int k) {
    if (k < 0 || k > n) return 0;
    std::int64_t value = 1;
    for (int i = 1; i <= k; ++i) value = value * (n-i+1) / i;
    return static_cast<int>(value);
}

inline void check_focus(Mask focus) {
    if ((focus >> 45) || __builtin_popcountll(focus) != 15)
        throw std::invalid_argument("expected a 15-ball focus among 45");
}

struct Model {
    std::array<int,7> capacity{}, fair_mass{};
    std::array<std::array<double,7>,7> probability{};
    Model() {
        for (int h=0; h<=6; ++h) {
            capacity[h] = choose(15,h)*choose(30,6-h);
            fair_mass[h] = capacity[h];
            for (int k=0; k<=6; ++k) {
                std::int64_t ways = 0;
                for (int x=0; x<=3; ++x)
                    ways += std::int64_t{choose(k,x)}*choose(15-k,h-x)
                            *choose(6-k,3-x)*choose(24+k,6-h-(3-x));
                probability[h][k] = static_cast<double>(ways)/capacity[h];
            }
        }
    }
};

inline const Model& model() {
    static const Model lookup{};
    return lookup;
}

using Subsets = std::array<std::vector<std::uint32_t>,7>;

inline Subsets relative_subsets(int n) {
    Subsets subsets;
    subsets[0].push_back(0);
    for (int k=1; k<=6; ++k) {
        auto& list = subsets[k];
        list.reserve(choose(n,k));
        std::uint32_t m = (1U<<k)-1;
        while (m < (1U<<n)) {
            list.push_back(m);
            const auto low = m & (0U-m);
            const auto next = m+low;
            m = next | (((next^m)>>2)/low);
        }
    }
    return subsets;
}

struct Library {
    Subsets inside = relative_subsets(15);
    Subsets outside = relative_subsets(30);
};

inline const Library& library() {
    static const Library result;
    return result;
}

}  // namespace detail

inline Design fit(const Pool& parent, const Pool& kept, Mask focus, bool conditional) {
    detail::check_focus(focus);
    const int additions = static_cast<int>(parent.size()) - static_cast<int>(kept.size());
    if (parent.size()!=12000 || additions<=0 || additions%20)
        throw std::invalid_argument("expected positive donor count divisible by 20 in a 12000-ticket pool");
    const auto& model = detail::model();
    auto weights = model.fair_mass;
    if (conditional) {
        weights.fill(0);
        for (Mask ticket : parent) ++weights[__builtin_popcountll(ticket & focus)];
    }
    std::array<int,7> kept_counts{};
    for (Mask ticket : kept) ++kept_counts[__builtin_popcountll(ticket & focus)];
    std::array<double,7> base{};
    for (int h=0; h<=6; ++h)
        for (int k=0; k<=6; ++k)
            base[k] += kept_counts[h]*model.probability[h][k];
    Design best{-1,-1,0};
    int best_band = -1, best_low = 0;
    double best_deviation = 0;
    for (int a=0; a<6; ++a) for (int b=a+1; b<=6; ++b) {
        for (int parts=0; parts<=20; ++parts) {
            int count_a = (additions/20)*parts, count_b = additions-count_a;
            if (count_a > model.capacity[a]-kept_counts[a] ||
                count_b > model.capacity[b]-kept_counts[b]) continue;
            int band = 0, low = 0;
            double deviation = 0;
            for (int k=0; k<=6; ++k) {
                double value = base[k] + count_a*model.probability[a][k] + count_b*model.probability[b][k];
                if (value >= 415 && value <= 485) {
                    band += weights[k];
                    deviation += weights[k]*std::abs(value-450);
                }
                if (value < 200) low += weights[k];
            }
            if (band>best_band || (band==best_band && (low<best_low ||
                (low==best_low && deviation < best_deviation-1e-8)))) {
                best = {a,b,parts};
                best_band = band;
                best_low = low;
                best_deviation = deviation;
            }
        }
    }
    if (best.h1 < 0) throw std::runtime_error("no feasible donor design for retained pool");
    return best;
}

class Sampler {
    using Scatter = std::array<std::array<Mask,256>,4>;
    Design design;
    std::mt19937_64 rng;
    std::array<Scatter,2> labels{};
    std::array<std::uint64_t,7> threshold{};

    Mask expand(int side, std::uint32_t compact) const {
        const auto& t = labels[side];
        return t[0][compact & 255] | t[1][(compact>>8) & 255] |
               t[2][(compact>>16) & 255] | t[3][compact>>24];
    }

public:
    Sampler(Mask focus, Design d, std::uint64_t seed) : design(d), rng(seed) {
        detail::check_focus(focus);
        if (d.h1<0 || d.h2>6 || d.h1>=d.h2 || d.parts<0 || d.parts>20)
            throw std::invalid_argument("invalid focus-count donor design");
        std::array<std::array<Mask,32>,2> bit{};
        std::array<int,2> count{};
        for (int i=0; i<45; ++i) {
            const Mask m = Mask{1}<<i;
            const int side = (m & focus) ? 0 : 1;
            bit[side][count[side]++] = m;
        }
        for (int side=0; side<2; ++side)
            for (int chunk=0; chunk<4; ++chunk)
                for (int key=1; key<256; ++key)
                    labels[side][chunk][key] = labels[side][chunk][key&(key-1)] |
                        bit[side][8*chunk+__builtin_ctz(static_cast<unsigned>(key))];
        const auto& cap = detail::model().capacity;
        for (int h=0; h<=6; ++h) threshold[h] = (Mask{0}-cap[h])%cap[h];
    }

    Mask next(int admittedSlot) {
        if (admittedSlot<0) throw std::invalid_argument("negative donor slot");
        const int h = (admittedSlot%20 < design.parts) ? design.h1 : design.h2;
        const auto cap = static_cast<Mask>(detail::model().capacity[h]);
        __uint128_t product;
        do { product = static_cast<__uint128_t>(rng()) * cap; }
        while (static_cast<Mask>(product) < threshold[h]);
        const auto rank = static_cast<Mask>(product>>64);
        const auto& lib = detail::library();
        const auto& in = lib.inside[h];
        const auto& out = lib.outside[6-h];
        return expand(0,in[rank%in.size()]) | expand(1,out[rank/in.size()]);
    }
};

}  // namespace rb
