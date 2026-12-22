#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace ticket_shape_detail {

constexpr int bin_count = 14;
constexpr std::int64_t all_tickets = 8145060;

inline int bin(std::uint64_t ticket) {
    constexpr std::uint64_t odd_numbers = 0x155555555555ULL;
    const int odds = __builtin_popcountll(ticket & odd_numbers);
    const bool adjacent = (ticket & (ticket >> 1)) != 0;
    return 2 * odds + static_cast<int>(adjacent);
}

inline std::array<std::int64_t, bin_count> fair_counts() {
    using State = std::array<std::array<std::array<std::array<std::int64_t, 2>, 2>, 7>, 7>;
    State counts{};
    counts[0][0][0][0] = 1;
    for (int ball = 1; ball <= 45; ++ball) {
        State next{};
        for (int chosen = 0; chosen <= 6; ++chosen) {
            for (int odds = 0; odds <= chosen; ++odds) {
                for (int last = 0; last <= 1; ++last) {
                    for (int adjacent = 0; adjacent <= 1; ++adjacent) {
                        const auto previous = counts[chosen][odds][last][adjacent];
                        next[chosen][odds][0][adjacent] += previous;
                        if (chosen < 6) {
                            next[chosen + 1][odds + (ball % 2)][1][adjacent | last] += previous;
                        }
                    }
                }
            }
        }
        counts = next;
    }
    std::array<std::int64_t, bin_count> result{};
    for (int odds = 0; odds <= 6; ++odds) {
        for (int adjacent = 0; adjacent <= 1; ++adjacent) {
            result[2 * odds + adjacent] = counts[6][odds][0][adjacent] + counts[6][odds][1][adjacent];
        }
    }
    return result;
}

}  // namespace ticket_shape_detail

inline std::vector<int> shape(const std::vector<std::uint64_t>& pool,
                              const std::vector<std::uint64_t>& history) {
    using namespace ticket_shape_detail;
    if (pool.size() < 10) throw std::invalid_argument("shape requires ten candidate tickets");
    static const auto fair = fair_counts();
    const int end = static_cast<int>(history.size());
    const int half = std::min(78, end / 2);
    std::array<int, bin_count> older{}, recent{}, seats{};
    for (int i = 0; i < half; ++i) {
        ++older[bin(history[end - 2 * half + i])];
        ++recent[bin(history[end - half + i])];
    }
    std::array<std::int64_t, bin_count> weight{};
    for (int b = 0; b < bin_count; ++b) {
        weight[b] = std::min(older[b], recent[b]) * all_tickets + 39 * fair[b];
    }

    std::array<std::vector<int>, bin_count> by_bin;
    for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
        by_bin[bin(pool[i])].push_back(i);
    }
    std::array<int, 45> uses{};
    std::vector<bool> selected(pool.size());
    std::vector<int> result;
    for (int pick = 0; pick < 10; ++pick) {
        int best_bin = -1;
        for (int b = 0; b < bin_count; ++b) {
            if (by_bin[b].size() == static_cast<std::size_t>(seats[b])) continue;
            if (best_bin < 0 || weight[b] * (1 + seats[best_bin]) > weight[best_bin] * (1 + seats[b])) {
                best_bin = b;
            }
        }
        int best_game = -1;
        int least_reuse = 61;
        for (int i : by_bin[best_bin]) {
            if (selected[i]) continue;
            int reuse = 0;
            for (auto bits = pool[i]; bits; bits &= bits - 1) {
                reuse += uses[__builtin_ctzll(bits)];
            }
            if (reuse < least_reuse) {
                least_reuse = reuse;
                best_game = i;
                if (reuse == 0) break;
            }
        }
        result.push_back(best_game);
        selected[best_game] = true;
        ++seats[best_bin];
        for (auto bits = pool[best_game]; bits; bits &= bits - 1) {
            ++uses[__builtin_ctzll(bits)];
        }
    }
    return result;
}
