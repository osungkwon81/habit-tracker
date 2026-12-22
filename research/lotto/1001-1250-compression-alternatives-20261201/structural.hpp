#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace compression_structure {

using Balls = std::array<int, 6>;

inline std::vector<Balls> decode(const std::vector<uint64_t>& pool) {
    if (pool.size() < 10) throw std::invalid_argument("ten distinct candidates required");
    std::vector<Balls> result;
    result.reserve(pool.size());
    for (uint64_t game : pool) {
        if ((game >> 45) != 0 || __builtin_popcountll(game) != 6)
            throw std::invalid_argument("invalid lottery candidate");
        Balls balls{};
        for (int& ball : balls) {
            ball = __builtin_ctzll(game);
            game &= game - 1;
        }
        result.push_back(balls);
    }
    return result;
}

} // namespace compression_structure

inline std::vector<int> marginal(const std::vector<uint64_t>& pool,
                                 const std::vector<uint64_t>& /*history*/) {
    const auto games = compression_structure::decode(pool);
    const int size = static_cast<int>(games.size());
    std::array<int, 45> frequency{}, uses{};
    for (const auto& balls : games)
        for (int ball : balls) ++frequency[ball];
    std::vector<bool> taken(size);
    std::vector<int> result;
    for (int slot = 1; slot <= 10; ++slot) {
        std::array<int64_t, 45> residual{};
        for (int ball = 0; ball < 45; ++ball)
            residual[ball] = int64_t(size) * uses[ball] - int64_t(slot) * frequency[ball];
        int best = -1;
        int64_t lowest = std::numeric_limits<int64_t>::max();
        for (int candidate = 0; candidate < size; ++candidate) {
            if (taken[candidate]) continue;
            int64_t value = 0;
            for (int ball : games[candidate]) value += residual[ball];
            if (value < lowest) {
                best = candidate;
                lowest = value;
            }
        }
        result.push_back(best);
        taken[best] = true;
        for (int ball : games[best]) ++uses[ball];
    }
    return result;
}

inline std::vector<int> consensus(const std::vector<uint64_t>& pool,
                                  const std::vector<uint64_t>& history) {
    if (history.size() < 156) throw std::invalid_argument("156 completed draws required");
    const auto games = compression_structure::decode(pool);
    const int size = static_cast<int>(games.size());
    constexpr std::array<int, 3> lengths{16, 36, 104};
    std::array<std::array<int, 45>, 3> counts{};
    auto past = history.rbegin();
    for (int window = 0; window < 3; ++window) {
        for (int i = 0; i < lengths[window]; ++i, ++past) {
            uint64_t game = *past;
            if ((game >> 45) != 0 || __builtin_popcountll(game) != 6)
                throw std::invalid_argument("invalid historical main-number mask");
            while (game) {
                ++counts[window][__builtin_ctzll(game)];
                game &= game - 1;
            }
        }
    }
    std::array<int, 45> uses{};
    std::vector<bool> taken(size);
    std::vector<int> result;
    for (int slot = 0; slot < 10; ++slot) {
        // Common multiples make the normalized window and reuse scores exact integers.
        std::array<std::array<int, 3>, 45> value{};
        for (int ball = 0; ball < 45; ++ball) {
            for (int window = 0; window < 3; ++window)
                value[ball][window] = counts[window][ball] * (1872 / lengths[window])
                                      * (2520 / (1 + uses[ball]));
        }
        int best = -1, highest = -1;
        for (int candidate = 0; candidate < size; ++candidate) {
            if (taken[candidate]) continue;
            std::array<int, 3> sums{};
            for (int ball : games[candidate]) {
                for (int window = 0; window < 3; ++window) sums[window] += value[ball][window];
            }
            const int weakest = *std::min_element(sums.begin(), sums.end());
            if (weakest > highest) {
                best = candidate;
                highest = weakest;
            }
        }
        result.push_back(best);
        taken[best] = true;
        for (int ball : games[best]) ++uses[ball];
    }
    return result;
}
