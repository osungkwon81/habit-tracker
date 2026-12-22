#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

namespace slatebatch {
namespace detail {
using Mask = std::uint64_t;
constexpr int bank_size = 48;
constexpr int scenario_count = 64;
using Slate = std::array<int, 10>;
using Samples = std::array<Mask, scenario_count>;
using Score = std::array<int, 3>;

inline Samples scenarios(const std::vector<int>& bag, std::uint64_t seed) {
    std::mt19937_64 rng(seed);
    std::uniform_int_distribution<int> index(0, static_cast<int>(bag.size()) - 1);
    Samples result{};
    for (Mask& m : result) {
        while (__builtin_popcountll(m) < 6) m |= Mask{1} << bag[index(rng)];
    }
    return result;
}

inline std::array<Slate,bank_size> bank(int size, std::uint64_t seed) {
    std::mt19937_64 rng(seed);
    std::uniform_int_distribution<int> index(0, size - 1);
    std::array<Slate,bank_size> result{};
    for (Slate& s : result) {
        for (auto it = s.begin(); it != s.end(); ++it) {
            do { *it = index(rng); } while (std::find(s.begin(),it,*it) != it);
        }
    }
    return result;
}

inline Score span(const std::array<Mask,10>& games, int mark,
                  std::array<int,14190>& triples, std::array<int,990>& pairs) {
    int nt = 0, np = 0;
    for (Mask m : games) {
        std::array<int,6> balls{};
        for (int& b : balls) {
            b = __builtin_ctzll(m);
            m &= m-1;
        }
        for (int k = 1; k < 6; ++k) {
            int c = balls[k], pair_prefix = c*(c-1)/2, triple_prefix = pair_prefix*(c-2)/3;
            for (int j = 0; j < k; ++j) {
                int b = balls[j], p = pair_prefix + b;
                if (pairs[p] != mark) { pairs[p] = mark; ++np; }
                int prefix = triple_prefix + b*(b-1)/2;
                for (int i = 0; i < j; ++i) {
                    int t = prefix + balls[i];
                    if (triples[t] != mark) { triples[t] = mark; ++nt; }
                }
            }
        }
    }
    return {nt,np,0};
}

inline Score common(const std::array<Mask,10>& games) {
    int total = 0;
    for (int i = 0; i < 10; ++i) {
        for (int j = 0; j < i; ++j) total += __builtin_popcountll(games[i] & games[j]);
    }
    return {total,0,0};
}

inline Score downside(const std::array<Mask,10>& games, const Samples& draws) {
    std::array<int,7> frequency{};
    int total = 0;
    for (Mask draw : draws) {
        int highest = 0;
        for (Mask game : games) highest = std::max(highest,__builtin_popcountll(game & draw));
        ++frequency[highest];
        total += highest;
    }
    int left = scenario_count/4, tail = 0;
    for (int hits = 0; left > 0; ++hits) {
        int n = std::min(frequency[hits],left);
        left -= n;
        tail += n*hits;
    }
    return {tail,total,0};
}

inline Score simultaneous(const std::array<Mask,10>& games, const Samples& draws) {
    int double_hits = 0, fours = 0, threes = 0;
    for (Mask draw : draws) {
        int hits_this_round = 0;
        for (Mask game : games) {
            int n = __builtin_popcountll(game & draw);
            hits_this_round += n >= 3;
            fours += n >= 4;
        }
        threes += hits_this_round;
        double_hits += hits_this_round*(hits_this_round-1)/2;
    }
    return {double_hits,fours,threes};
}

inline Score eras(const std::array<Mask,10>& games, const std::vector<Mask>& history) {
    std::array<int,4> thirds{};
    int fours = 0;
    for (int i = 0; i < 156; ++i) {
        int best = 0;
        for (Mask game : games) best = std::max(best,__builtin_popcountll(game & history[i]));
        thirds[i/39] += best >= 3;
        fours += best >= 4;
    }
    return {*std::min_element(thirds.begin(),thirds.end()),std::accumulate(thirds.begin(),thirds.end(),0),fours};
}
} // namespace detail

inline std::vector<std::vector<int>> make(const std::vector<std::uint64_t>& pool,
                                          const std::vector<std::uint64_t>& history,
                                          std::uint64_t seed) {
    using namespace detail;
    if (pool.size() < 10 || history.size() != 156)
        throw std::invalid_argument("slates require ten raw slots and 156 prior draws");
    auto portfolios = bank(static_cast<int>(pool.size()),seed ^ 0xb27a329425366f45ULL);
    std::vector<int> balls(45);
    std::iota(balls.begin(),balls.end(),0);
    auto uniform = scenarios(balls,seed ^ 0x39d476a3d61f0271ULL);
    std::array<int,45> counts{};
    for (int i = 104; i < 156; ++i) {
        for (Mask m = history[i]; m; m &= m-1) ++counts[__builtin_ctzll(m)];
    }
    std::stable_sort(balls.begin(),balls.end(),[&](int a,int b){return counts[a] < counts[b];});
    std::vector<int> weighted = balls;
    for (int i = 0; i < 15; ++i) weighted.insert(weighted.end(),3,balls[i]);
    auto contrarian = scenarios(weighted,seed ^ 0xa42852276d1bf799ULL);
    std::array<int,14190> triples{};
    std::array<int,990> pairs{};
    std::array<Score,5> top{};
    std::array<int,5> winners{};
    for (int k = 0; k < bank_size; ++k) {
        std::array<Mask,10> games;
        for (size_t i = 0; i < games.size(); ++i) games[i] = pool[portfolios[k][i]];
        std::array<Score,5> metrics = {span(games,k+1,triples,pairs),common(games),
                                       downside(games,uniform),simultaneous(games,contrarian),eras(games,history)};
        for (int j = 0; j < 5; ++j) {
            if (k == 0 || metrics[j] > top[j]) {
                top[j] = metrics[j];
                winners[j] = k;
            }
        }
    }
    std::vector<std::vector<int>> result;
    for (int k : winners) result.emplace_back(portfolios[k].begin(),portfolios[k].end());
    return result;
}
} // namespace slatebatch
