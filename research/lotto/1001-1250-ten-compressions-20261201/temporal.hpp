#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace temporal_detail {
using Masks = std::vector<std::uint64_t>;
using BallValues = std::array<int, 45>;

inline void check(const Masks& pool, const Masks& history) {
    if (pool.size() < 10 || history.size() < 12)
        throw std::invalid_argument("insufficient lottery pool or history for ten temporal selections");
}

template<class Function>
inline void each_ball(std::uint64_t game, Function visit) {
    for (; game; game &= game - 1) visit(__builtin_ctzll(game));
}

inline int smoothed(int hits, int observations) {
    // 30 fair pseudo-draws yield 4 appearances per ball; rounding defines exact ticket ties.
    return ((hits + 4) * 1000000 + (observations + 30) / 2) / (observations + 30);
}

inline int bucket(int gap) {
    if (gap == 0) return 0;
    if (gap <= 2) return 1;
    if (gap <= 5) return 2;
    if (gap <= 10) return 3;
    return 4;
}
}

inline std::vector<int> transition(const temporal_detail::Masks& pool,
                                   const temporal_detail::Masks& history) {
    using namespace temporal_detail;
    check(pool, history);
    std::array<BallValues, 45> hits{};
    BallValues exposures{}, values{};
    const auto last = history.back();
    for (std::size_t next = 1; next < history.size(); ++next) {
        each_ball(history[next - 1] & last, [&](int antecedent) {
            ++exposures[antecedent];
            each_ball(history[next], [&](int ball) { ++hits[antecedent][ball]; });
        });
    }
    each_ball(last, [&](int antecedent) {
        for (int ball = 0; ball < 45; ++ball)
            values[ball] += smoothed(hits[antecedent][ball], exposures[antecedent]);
    });
    std::vector<int> scores(pool.size());
    std::vector<int> indices(pool.size());
    std::iota(indices.begin(), indices.end(), 0);
    for (std::size_t i = 0; i < pool.size(); ++i)
        each_ball(pool[i], [&](int ball) { scores[i] += values[ball]; });
    std::partial_sort(indices.begin(), indices.begin() + 10, indices.end(), [&](int a, int b) {
        return scores[a] != scores[b] ? scores[a] > scores[b] : a < b;
    });
    indices.resize(10);
    return indices;
}

inline std::vector<int> renewal(const temporal_detail::Masks& pool,
                                const temporal_detail::Masks& history) {
    using namespace temporal_detail;
    check(pool, history);
    std::array<std::array<int, 5>, 45> hits{}, risk{};
    BallValues last, base{}, uses{};
    last.fill(-1);
    for (int t = 0; t < static_cast<int>(history.size()); ++t) {
        for (int ball = 0; ball < 45; ++ball) {
            const bool appeared = (history[t] & (std::uint64_t{1} << ball)) != 0;
            if (last[ball] >= 0) {
                const int bin = bucket(t - 1 - last[ball]);
                ++risk[ball][bin];
                hits[ball][bin] += appeared;
            }
            if (appeared) last[ball] = t;
        }
    }
    for (int ball = 0; ball < 45; ++ball) {
        if (last[ball] < 0) {
            base[ball] = smoothed(0, 0);
        } else {
            const int bin = bucket(static_cast<int>(history.size()) - 1 - last[ball]);
            base[ball] = smoothed(hits[ball][bin], risk[ball][bin]);
        }
    }
    std::vector<int> selected;
    std::vector<bool> taken(pool.size(), false);
    for (int k = 0; k < 10; ++k) {
        std::array<std::int64_t, 45> values{};
        for (int ball = 0; ball < 45; ++ball)
            values[ball] = std::int64_t(base[ball]) * (2520 / (uses[ball] + 1));
        int best = -1;
        std::int64_t highest = -1;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            if (taken[i]) continue;
            std::int64_t score = 0;
            each_ball(pool[i], [&](int ball) { score += values[ball]; });
            if (score > highest) {
                best = i;
                highest = score;
            }
        }
        selected.push_back(best);
        taken[best] = true;
        each_ball(pool[best], [&](int ball) { ++uses[ball]; });
    }
    return selected;
}

inline std::vector<int> successor(const temporal_detail::Masks& pool,
                                  const temporal_detail::Masks& history) {
    using namespace temporal_detail;
    check(pool, history);
    const int end = static_cast<int>(history.size()) - 1;
    std::vector<int> candidates(end - 1), similarity(end);
    std::iota(candidates.begin(), candidates.end(), 1);
    for (int i : candidates)
        similarity[i] = 2 * __builtin_popcountll(history[i] & history[end])
                          + __builtin_popcountll(history[i - 1] & history[end - 1]);
    std::partial_sort(candidates.begin(), candidates.begin() + 10, candidates.end(), [&](int a, int b) {
        return similarity[a] != similarity[b] ? similarity[a] > similarity[b] : a > b;
    });
    std::vector<bool> taken(pool.size(), false);
    std::vector<int> selected;
    for (int k = 0; k < 10; ++k) {
        const auto target = history[candidates[k] + 1];
        int best = -1, highest = -1;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            if (taken[i]) continue;
            const int score = __builtin_popcountll(pool[i] & target);
            if (score > highest) {
                best = i;
                highest = score;
                if (score == 6) break;
            }
        }
        taken[best] = true;
        selected.push_back(best);
    }
    return selected;
}
