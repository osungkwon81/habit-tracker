#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace scenario_detail {

constexpr std::size_t window = 156;
constexpr int game_count = 10;
using RoundBits = std::array<std::uint64_t, (window + 63) / 64>;

struct Coverage {
    RoundBits four{};
    RoundBits three{};
};

inline int additional(const RoundBits& candidate, const RoundBits& covered) {
    int count = 0;
    for (std::size_t i = 0; i < covered.size(); ++i)
        count += __builtin_popcountll(candidate[i] & ~covered[i]);
    return count;
}

template <class Visitor>
inline void visit_pairs(std::uint64_t game, Visitor visit) {
    while (game != 0) {
        const int first = __builtin_ctzll(game);
        game &= game - 1;
        for (std::uint64_t rest = game; rest != 0; rest &= rest - 1)
            visit(first * 45 + __builtin_ctzll(rest));
    }
}

}  // namespace scenario_detail

inline std::vector<int> analogue(const std::vector<std::uint64_t>& pool,
                                 const std::vector<std::uint64_t>& history) {
    using namespace scenario_detail;
    if (pool.size() < game_count) throw std::invalid_argument("analogue requires ten candidates");
    const std::size_t rounds = std::min(history.size(), window);
    const std::size_t start = history.size() - rounds;
    std::vector<Coverage> matches(pool.size());
    for (std::size_t i = 0; i < pool.size(); ++i) {
        for (std::size_t t = 0; t < rounds; ++t) {
            const int hits = __builtin_popcountll(pool[i] & history[start + t]);
            if (hits < 3) continue;
            const auto bit = std::uint64_t{1} << (t % 64);
            matches[i].three[t / 64] |= bit;
            if (hits >= 4) matches[i].four[t / 64] |= bit;
        }
    }
    Coverage covered;
    std::vector<bool> chosen(pool.size(), false);
    std::vector<int> result;
    for (int pick = 0; pick < game_count; ++pick) {
        int best = -1, best_four = -1, best_three = -1;
        for (std::size_t i = 0; i < pool.size(); ++i) {
            if (chosen[i]) continue;
            const int four = additional(matches[i].four, covered.four);
            if (four < best_four) continue;
            const int three = additional(matches[i].three, covered.three);
            if (four > best_four || three > best_three) {
                best = static_cast<int>(i);
                best_four = four;
                best_three = three;
            }
        }
        result.push_back(best);
        chosen[best] = true;
        for (std::size_t j = 0; j < covered.four.size(); ++j) {
            covered.four[j] |= matches[best].four[j];
            covered.three[j] |= matches[best].three[j];
        }
    }
    return result;
}

inline std::vector<int> paircover(const std::vector<std::uint64_t>& pool,
                                  const std::vector<std::uint64_t>& history) {
    using namespace scenario_detail;
    if (pool.size() < game_count) throw std::invalid_argument("paircover requires ten candidates");
    constexpr int pair_slots = 45 * 45;
    std::array<int, pair_slots> weights;
    weights.fill(1);
    const std::size_t start = history.size() - std::min(history.size(), window);
    for (std::size_t t = start; t < history.size(); ++t)
        visit_pairs(history[t], [&](int id) { ++weights[id]; });

    std::vector<int> scores(pool.size(), 0);
    std::array<std::vector<int>, pair_slots> slots_by_pair;
    for (std::size_t i = 0; i < pool.size(); ++i) {
        visit_pairs(pool[i], [&](int id) {
            scores[i] += weights[id];
            slots_by_pair[id].push_back(static_cast<int>(i));
        });
    }

    std::vector<int> result;
    std::array<bool, pair_slots> covered{};
    for (int pick = 0; pick < game_count; ++pick) {
        auto it = std::max_element(scores.begin(), scores.end());
        const auto best = static_cast<int>(it - scores.begin());
        result.push_back(best);
        scores[best] = -1;
        visit_pairs(pool[best], [&](int id) {
            if (covered[id]) return;
            covered[id] = true;
            for (int slot : slots_by_pair[id]) scores[slot] -= weights[id];
        });
    }
    return result;
}
