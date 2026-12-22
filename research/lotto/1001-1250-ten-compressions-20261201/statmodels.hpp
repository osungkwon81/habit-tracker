#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace ten_stats {

using Mask = std::uint64_t;
using Balls = std::array<int, 6>;

inline Balls decode(Mask game) {
    Balls balls{};
    for (int& ball : balls) {
        ball = __builtin_ctzll(game);
        game &= game - 1;
    }
    return balls;
}

inline int gap_bin(int gap) {
    return (gap > 2) + (gap > 5) + (gap > 9);
}

inline int spacing_pattern(Mask game) {
    const Balls balls = decode(game);
    int pattern = 0;
    for (int i = 1; i < 6; ++i) {
        pattern = 4 * pattern + gap_bin(balls[i] - balls[i - 1]);
    }
    return pattern;
}

template<class Visit>
inline void spacing_pairs(int pattern, Visit visit) {
    for (int i = 0; i < 4; ++i) {
        visit(pattern & 15);
        pattern >>= 2;
    }
}

}  // namespace ten_stats

inline std::vector<int> motif(const std::vector<std::uint64_t>& pool,
                              const std::vector<std::uint64_t>& history) {
    using namespace ten_stats;
    if (pool.size() < 10 || history.empty()) throw std::invalid_argument("motif input");
    std::array<int, 16> raw_counts{}, history_counts{};
    std::array<int, 1024> first;
    first.fill(-1);
    for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
        int pattern = spacing_pattern(pool[i]);
        if (first[pattern] < 0) first[pattern] = i;
        spacing_pairs(pattern, [&](int cell) { ++raw_counts[cell]; });
    }
    for (auto game : history) {
        spacing_pairs(spacing_pattern(game), [&](int cell) { ++history_counts[cell]; });
    }
    std::array<int, 16> log_ratio{};
    for (int i = 0; i < 16; ++i) {
        double raw_p = (raw_counts[i] + 1.) / (4. * pool.size() + 16.);
        double historical_p = (history_counts[i] + 32. * raw_p) / (4. * history.size() + 32.);
        log_ratio[i] = static_cast<int>(std::lround(1000. * std::log(historical_p / raw_p)));
    }
    std::array<int, 1024> score{};
    std::vector<int> patterns;
    for (int p = 0; p < 1024; ++p) {
        if (first[p] < 0) continue;
        spacing_pairs(p, [&](int cell) { score[p] += log_ratio[cell]; });
        patterns.push_back(p);
    }
    std::sort(patterns.begin(), patterns.end(), [&](int a, int b) {
        return score[a] != score[b] ? score[a] > score[b] : first[a] < first[b];
    });
    std::vector<int> selected;
    for (int p : patterns) {
        selected.push_back(first[p]);
        if (selected.size() == 10) return selected;
    }
    for (int i = 0; selected.size() < 10; ++i) {
        if (std::find(selected.begin(), selected.end(), i) == selected.end()) selected.push_back(i);
    }
    return selected;
}

inline std::vector<int> latent(const std::vector<std::uint64_t>& pool,
                               const std::vector<std::uint64_t>& history) {
    using namespace ten_stats;
    if (pool.size() < 10 || history.empty()) throw std::invalid_argument("latent input");
    std::array<int, 45> counts{};
    std::array<std::array<int, 45>, 45> pairs{}, weights{};
    for (auto game : history) {
        const Balls balls = decode(game);
        for (int i = 0; i < 6; ++i) {
            ++counts[balls[i]];
            for (int j = 0; j < i; ++j) ++pairs[balls[j]][balls[i]];
        }
    }
    for (int i = 0; i < 45; ++i) {
        for (int j = i + 1; j < 45; ++j) {
            // With six distinct uniform draws, joint inclusion / product of marginals = (5/44)/(6/45).
            double expected = counts[i] * counts[j] * (5. * 45.) / (history.size() * 6. * 44.);
            weights[i][j] = static_cast<int>(std::lround(1000. * std::log((pairs[i][j]+2.) / (expected+2.))));
        }
    }
    std::vector<int> scores(pool.size());
    for (int t = 0; t < static_cast<int>(pool.size()); ++t) {
        const Balls balls = decode(pool[t]);
        for (int i = 0; i < 6; ++i) {
            for (int j = 0; j < i; ++j) scores[t] += weights[balls[j]][balls[i]];
        }
    }
    std::vector<int> result;
    for (int k = 0; k < 10; ++k) {
        auto it = std::max_element(scores.begin(), scores.end());
        int best = static_cast<int>(it - scores.begin());
        result.push_back(best);
        *it = std::numeric_limits<int>::min() / 2;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            scores[i] -= 350 * __builtin_popcountll(pool[i] & pool[best]);
        }
    }
    return result;
}

inline std::vector<int> walkforward(const std::vector<std::uint64_t>& pool,
                                    const std::vector<std::uint64_t>& history) {
    using namespace ten_stats;
    const int size = static_cast<int>(history.size());
    if (pool.size() < 10 || size < 130) throw std::invalid_argument("walkforward input");
    std::vector<std::array<int, 45>> prefix(size + 1);
    for (int r = 0; r < size; ++r) {
        prefix[r + 1] = prefix[r];
        for (int ball : decode(history[r])) ++prefix[r + 1][ball];
    }
    int chosen = 0;
    std::int64_t best_error = 0, best_den = 1;
    for (int window : {8, 26, 78}) {
        // The smoothed probability is (5*hits + 8) / (5*(window + 12)).
        const int denominator = 5 * (window + 12);
        std::int64_t error = 0;
        for (int t = size - 52; t < size; ++t) {
            for (int i = 0; i < 45; ++i) {
                int hits = prefix[t][i] - prefix[t-window][i];
                int actual = static_cast<int>((history[t] >> i) & 1);
                int diff = 5 * hits + 8 - denominator * actual;
                error += diff * diff;
            }
        }
        std::int64_t den_squared = denominator * denominator;
        if (!chosen || error * best_den < best_error * den_squared) {
            chosen = window;
            best_error = error;
            best_den = den_squared;
        }
    }
    std::array<int, 45> frequency{};
    for (int i = 0; i < 45; ++i) frequency[i] = prefix[size][i] - prefix[size-chosen][i];
    std::vector<int> scores(pool.size()), order(pool.size());
    std::iota(order.begin(), order.end(), 0);
    for (int t = 0; t < static_cast<int>(pool.size()); ++t) {
        for (int ball : decode(pool[t])) scores[t] += frequency[ball];
    }
    std::partial_sort(order.begin(), order.begin() + 10, order.end(), [&](int a, int b) {
        return scores[a] != scores[b] ? scores[a] > scores[b] : a < b;
    });
    order.resize(10);
    return order;
}
