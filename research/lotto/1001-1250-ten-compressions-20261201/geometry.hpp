#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace lotto_geometry {
using Pool = std::vector<std::uint64_t>;
using Coordinates = std::array<int, 6>;

inline std::vector<Coordinates> coordinates(const Pool& pool) {
    if (pool.size() < 10) throw std::invalid_argument("expected at least ten tickets");
    std::vector<Coordinates> tickets(pool.size());
    for (std::size_t i = 0; i < pool.size(); ++i) {
        auto bits = pool[i];
        if ((bits >> 45) || __builtin_popcountll(bits) != 6) {
            throw std::invalid_argument("expected a six-ball ticket");
        }
        for (auto& ball : tickets[i]) {
            ball = __builtin_ctzll(bits);
            bits &= bits - 1;
        }
    }
    return tickets;
}
}  // namespace lotto_geometry

inline std::vector<int> determinant(const lotto_geometry::Pool& pool, const lotto_geometry::Pool&) {
    const auto tickets = lotto_geometry::coordinates(pool);
    std::vector<double> residual(pool.size(), 6.0);
    std::vector<bool> selected(pool.size());
    std::vector<std::array<double, 45>> basis;
    std::vector<int> result;
    for (int seat = 0; seat < 10; ++seat) {
        int best = -1;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            if (!selected[i] && (best < 0 || residual[i] > residual[best] + 1e-11)) best = i;
        }
        selected[best] = true;
        result.push_back(best);
        if (seat == 9) break;

        std::array<double, 45> direction{};
        for (int ball : tickets[best]) direction[ball] = 1;
        for (const auto& old : basis) {
            const double dot = std::inner_product(direction.begin(), direction.end(), old.begin(), 0.0);
            for (int b = 0; b < 45; ++b) direction[b] -= dot * old[b];
        }
        const double norm = std::sqrt(std::inner_product(direction.begin(), direction.end(), direction.begin(), 0.0));
        if (norm < 1e-10) continue;
        for (double& value : direction) value /= norm;
        basis.push_back(direction);
        for (std::size_t i = 0; i < tickets.size(); ++i) {
            if (selected[i]) continue;
            double dot = 0;
            for (int ball : tickets[i]) dot += direction[ball];
            residual[i] = std::max(0.0, residual[i] - dot * dot);
        }
    }
    return result;
}

inline std::vector<int> maximinRank(const lotto_geometry::Pool& pool, const lotto_geometry::Pool&) {
    const auto tickets = lotto_geometry::coordinates(pool);
    std::array<std::int64_t, 6> sums{};
    const auto count = static_cast<std::int64_t>(pool.size());
    for (const auto& ticket : tickets) {
        for (int j = 0; j < 6; ++j) sums[j] += ticket[j];
    }
    int best = -1;
    std::int64_t closest = std::numeric_limits<std::int64_t>::max();
    for (int i = 0; i < static_cast<int>(tickets.size()); ++i) {
        std::int64_t dist = 0;
        for (int j = 0; j < 6; ++j) {
            const auto delta = count * tickets[i][j] - sums[j];
            dist += delta * delta;
        }
        if (dist < closest) {
            closest = dist;
            best = i;
        }
    }
    std::vector<int> result;
    std::vector<int> nearest(pool.size(), std::numeric_limits<int>::max());
    for (int seat = 0; seat < 10; ++seat) {
        result.push_back(best);
        nearest[best] = -1;
        if (seat == 9) break;
        for (std::size_t i = 0; i < tickets.size(); ++i) {
            if (nearest[i] == -1) continue;
            int dist = 0;
            for (int j = 0; j < 6; ++j) {
                const auto delta = tickets[i][j] - tickets[best][j];
                dist += delta * delta;
            }
            nearest[i] = std::min(nearest[i], dist);
        }
        best = static_cast<int>(std::max_element(nearest.begin(), nearest.end()) - nearest.begin());
    }
    return result;
}

inline std::vector<int> wheel(const lotto_geometry::Pool& pool, const lotto_geometry::Pool&) {
    const auto tickets = lotto_geometry::coordinates(pool);
    std::array<int, 45> counts{}, order{}, core_bit{};
    for (const auto& ticket : tickets) {
        for (int ball : ticket) ++counts[ball];
    }
    std::iota(order.begin(), order.end(), 0);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return counts[a] > counts[b]; });
    for (int i = 0; i < 9; ++i) core_bit[order[i]] = 1 << i;

    constexpr int size = 1 << 9;
    std::array<int, size> containing{}, weight{}, core_size{};
    std::vector<int> masks(tickets.size());
    for (std::size_t i = 0; i < tickets.size(); ++i) {
        for (int ball : tickets[i]) masks[i] |= core_bit[ball];
        ++containing[masks[i]];
    }
    for (int bit = 1; bit < size; bit <<= 1) {
        for (int mask = 0; mask < size; ++mask) {
            if (!(mask & bit)) containing[mask] += containing[mask | bit];
        }
    }
    for (int mask = 0; mask < size; ++mask) {
        core_size[mask] = __builtin_popcount(static_cast<unsigned>(mask));
        if (core_size[mask] == 4) weight[mask] = 1 + containing[mask];
    }

    std::vector<int> overlap(pool.size());
    std::vector<bool> selected(pool.size());
    std::vector<int> result;
    for (int seat = 0; seat < 10; ++seat) {
        auto gain = weight;
        for (int bit = 1; bit < size; bit <<= 1) {
            for (int mask = 0; mask < size; ++mask) {
                if (mask & bit) gain[mask] += gain[mask ^ bit];
            }
        }
        int best = -1;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            if (selected[i]) continue;
            const auto priority = [&](int index) {
                const int mask = masks[index];
                return std::array<int, 3>{gain[mask], core_size[mask], -overlap[index]};
            };
            if (best < 0 || priority(i) > priority(best)) best = i;
        }
        result.push_back(best);
        selected[best] = true;
        if (seat == 9) break;
        for (int sub = masks[best]; sub; sub = (sub - 1) & masks[best]) weight[sub] = 0;
        for (std::size_t i = 0; i < pool.size(); ++i) {
            overlap[i] = std::max(overlap[i], __builtin_popcountll(pool[i] & pool[best]));
        }
    }
    return result;
}
