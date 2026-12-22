#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>

#include "geometry.hpp"
#include "statmodels.hpp"
#include "temporal.hpp"

namespace {
using Pool = std::vector<std::uint64_t>;

unsigned bounded(std::mt19937_64& rng, unsigned limit) {
    const auto threshold = (std::uint64_t{0} - limit) % limit;
    auto value = rng();
    while (value < threshold) value = rng();
    return static_cast<unsigned>(value % limit);
}

std::vector<int> latin(const Pool& pool, const Pool& history) {
    std::uint64_t seed = 0xb0e2b45a01a9f781ULL;
    for (auto past : history) seed = (seed ^ past) * 0x100000001b3ULL;
    std::mt19937_64 rng(seed);
    constexpr std::uint64_t all = (std::uint64_t{1} << 45) - 1;
    std::array<std::uint64_t, 10> targets{};
    for (int col = 0; col < 6; ++col) {
        std::array<int, 10> strata;
        std::iota(strata.begin(), strata.end(), 0);
        for (int left = 10; left > 1; --left)
            std::swap(strata[left-1], strata[bounded(rng, left)]);
        for (int i = 0; i < 10; ++i) {
            int available = 45 - col;
            int index = (strata[i] * available + bounded(rng, available)) / 10;
            auto rest = all ^ targets[i];
            while (index-- > 0) rest &= rest - 1;
            targets[i] |= rest & (0 - rest);
        }
    }
    std::vector<int> result;
    std::vector<bool> used(pool.size());
    for (auto target : targets) {
        int best = -1, best_hits = -1, best_distance = 1000;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            if (used[i]) continue;
            const int hits = __builtin_popcountll(target & pool[i]);
            if (hits < best_hits) continue;
            auto a = target, b = pool[i];
            int distance = 0;
            while (a) {
                distance += std::abs(__builtin_ctzll(a) - __builtin_ctzll(b));
                a &= a-1;
                b &= b-1;
            }
            if (hits > best_hits || distance < best_distance) {
                best = i;
                best_hits = hits;
                best_distance = distance;
            }
        }
        result.push_back(best);
        used[best] = true;
    }
    return result;
}
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw, weight;
    while (std::cin >> draw >> weight) {
        Pool history(156), pool(12000);
        for (auto& game : history) if (!(std::cin >> game)) return 1;
        for (auto& game : pool) if (!(std::cin >> game)) return 1;
        std::cout << draw << ' ' << weight;
        for (auto selector : {transition, renewal, successor, determinant, maximinRank, wheel,
                               motif, latent, walkforward, latin}) {
            auto slots = selector(pool, history);
            if (slots.size() != 10) return 2;
            for (int i : slots) std::cout << ' ' << i;
        }
        std::cout << std::endl;
    }
    return std::cin.eof() ? 0 : 1;
}
