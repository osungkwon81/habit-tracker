#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace sig20 {
using Mask = std::uint64_t;
using Scores = std::array<double, 45>;
using Balls = std::array<int, 6>;
constexpr double fair = 6.0 / 45.0;

inline Balls balls(Mask m) {
    Balls result{};
    for (auto& b : result) {
        b = __builtin_ctzll(m);
        m &= m - 1;
    }
    return result;
}

inline int present(Mask m, int b) {
    return (m >> b) & 1;
}

inline std::vector<int> best(const std::vector<double>& score) {
    std::vector<int> ids(score.size());
    std::iota(ids.begin(), ids.end(), 0);
    std::partial_sort(ids.begin(), ids.begin() + 10, ids.end(), [&](int i, int j) {
        return score[i] != score[j] ? score[i] > score[j] : i < j;
    });
    ids.resize(10);
    return ids;
}

inline double holt(const std::vector<Mask>& hist, int b) {
    double level = fair, slope = 0;
    for (auto m : hist) {
        const double prior = level + 0.80 * slope;
        const double next = 0.16 * present(m, b) + 0.84 * prior;
        slope = 0.06 * (next - level) + 0.94 * 0.80 * slope;
        level = next;
    }
    return std::clamp(level + 0.80 * slope, 0.0, 1.0);
}

inline double phase(const std::vector<Mask>& hist, int b) {
    int half = static_cast<int>(hist.size()) / 2;
    int selected = 2;
    double smallest = 1e9;
    for (int period = 2; period <= 12; ++period) {
        int hits[12]{}, obs[12]{};
        double error = 0;
        for (int t = 0; t < half; ++t) {
            int position = t % period;
            double prediction = (hits[position] + 12.0 * fair) / (obs[position] + 12);
            int y = present(hist[t], b);
            error += (prediction - y) * (prediction - y);
            hits[position] += y;
            ++obs[position];
        }
        if (error < smallest) {
            smallest = error;
            selected = period;
        }
    }
    int hits = 0, obs = 0;
    for (int t = static_cast<int>(hist.size()) - selected; t >= half; t -= selected) {
        hits += present(hist[t], b);
        ++obs;
    }
    return (hits + 12.0 * fair) / (obs + 12);
}

inline std::array<double, 2> shifts(const std::vector<Mask>& hist, int b) {
    const int half = static_cast<int>(hist.size()) / 2;
    int hits = 0;
    for (int t = 0; t < half; ++t) hits += present(hist[t], b);
    const double baseline = (hits + 12.0 * fair) / (half + 12);
    double up = 0, down = 0;
    for (std::size_t t = half; t < hist.size(); ++t) {
        const double delta = present(hist[t], b) - baseline;
        up = std::max(0.0, up + delta - 0.03);
        down = std::max(0.0, down - delta - 0.03);
    }
    return {up, down};
}

// Pool equally across the 45 balls. Count the 16 feature patterns once per fit.
inline int profile(const std::vector<Mask>& hist, int t, int b) {
    Mask early = hist[t-4] | hist[t-5] | hist[t-6] | hist[t-7];
    return present(hist[t-1], b) + 2 * present(hist[t-2], b) +
           4 * present(hist[t-3], b) + 8 * present(early, b);
}

inline Scores logistic(const std::vector<Mask>& hist) {
    std::array<int, 16> exposures{}, hits{};
    int n = static_cast<int>(hist.size());
    for (int t = 7; t < n; ++t) {
        for (int ball = 0; ball < 45; ++ball) {
            const int cell = profile(hist, t, ball);
            ++exposures[cell];
            hits[cell] += present(hist[t], ball);
        }
    }
    std::array<std::array<int, 6>, 16> features{};
    for (int p = 0; p < 16; ++p)
        features[p] = {1, p & 1, (p >> 1) & 1, (p >> 2) & 1, (p >> 3) & 1, (p & 3) == 3};
    std::array<double, 6> coef = {std::log(fair / (1.0 - fair)), 0, 0, 0, 0, 0};
    auto probability = [&](int cell) {
        double x = std::inner_product(coef.begin(), coef.end(), features[cell].begin(), 0.0);
        return 1.0 / (1.0 + std::exp(-x));
    };
    const double sample = 45.0 * (n - 7);
    for (int step = 0; step < 60; ++step) {
        std::array<double, 6> gradient{};
        for (int p = 0; p < 16; ++p) {
            double residual = probability(p) * exposures[p] - hits[p];
            for (int j = 0; j < 6; ++j) gradient[j] += residual * features[p][j];
        }
        for (int j = 0; j < 6; ++j)
            coef[j] -= 0.80 * (gradient[j] / sample + (j == 0 ? 0.0 : 0.02 * coef[j]));
    }
    Scores current{};
    for (int b = 0; b < 45; ++b) current[b] = probability(profile(hist, n, b));
    return current;
}

inline int triple(int a, int b, int c) {
    return a + b * (b - 1) / 2 + c * (c - 1) * (c - 2) / 6;
}

template<class F> inline void triples(const Balls& numbers, F f) {
    for (int i = 0; i < 4; ++i)
        for (int j = i+1; j < 5; ++j)
            for (int k = j+1; k < 6; ++k) f(triple(numbers[i], numbers[j], numbers[k]));
}

inline std::vector<std::vector<int>> select(const std::vector<Mask>& pool, const std::vector<Mask>& hist) {
    if (pool.size() < 10 || hist.size() != 156) throw std::invalid_argument("signals: expected >=10 tickets and 156 historical draws");
    std::array<Scores, 5> per_ball{};
    per_ball[3] = logistic(hist);
    for (int b = 0; b < 45; ++b) {
        per_ball[0][b] = holt(hist, b);
        per_ball[1][b] = phase(hist, b);
        auto direction = shifts(hist, b);
        per_ball[2][b] = direction[0];
        per_ball[4][b] = direction[1];
    }
    constexpr int ntriples = 45 * 44 * 43 / 6;
    std::vector<int> observed(ntriples);
    Scores frequencies{};
    for (auto m : hist) {
        const auto ns = balls(m);
        for (int b : ns) ++frequencies[b];
        triples(ns, [&](int t) { ++observed[t]; });
    }
    for (auto& p : frequencies) p = (p + 12.0 * fair) / (hist.size() + 12);
    constexpr double correction = (5.0/44) * (4.0/43) / (fair * fair);
    std::vector<double> lifts(ntriples);
    for (int c = 2; c < 45; ++c) {
        for (int b = 1; b < c; ++b) {
            for (int a = 0; a < b; ++a) {
                const double expected = hist.size() * correction * frequencies[a] * frequencies[b] * frequencies[c];
                const int t = triple(a, b, c);
                lifts[t] = std::log((observed[t]+1) / (expected+1));
            }
        }
    }
    std::array<std::vector<double>, 6> scores;
    for (auto& s : scores) s.resize(pool.size());
    for (std::size_t i = 0; i < pool.size(); ++i) {
        auto ns = balls(pool[i]);
        for (int k = 0; k < 5; ++k)
            for (int b : ns) scores[k][i] += per_ball[k][b];
        triples(ns, [&](int t) { scores[5][i] += lifts[t]; });
        // Equal theoretical sums follow generation order, regardless of floating-point summation order.
        for (auto& s : scores) s[i] = std::round(s[i] * 1e9);
    }
    const auto rising = best(scores[2]), falling = best(scores[4]);
    std::size_t ri = 0, fi = 0;
    std::vector<int> surprise;
    std::vector<bool> used(pool.size());
    for (int i = 0; i < 10; ++i) {
        auto& pos = i % 2 == 0 ? ri : fi;
        const auto& order = i % 2 == 0 ? rising : falling;
        while (used[order[pos]]) ++pos;
        const int candidate = order[pos++];
        surprise.push_back(candidate);
        used[candidate] = true;
    }
    return {best(scores[0]), best(scores[1]), surprise, best(scores[3]), best(scores[5])};
}
}  // namespace sig20
