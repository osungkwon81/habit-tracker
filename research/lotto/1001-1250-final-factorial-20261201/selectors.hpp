#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

namespace finalselect {
namespace detail {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Rng = std::mt19937_64;
constexpr int seats = 10;
constexpr int scenarios = 192;
constexpr int pairs = 45*44/2;

inline int index(Rng& rng, int n) {
    return std::uniform_int_distribution<int>(0,n-1)(rng);
}

inline Mask fair_draw(Rng& rng) {
    Mask game = 0;
    while (__builtin_popcountll(game) < 6) game |= Mask{1} << index(rng,45);
    return game;
}

inline int utility(const std::array<unsigned char,7>& counts) {
    int highest = 6;
    while (!counts[highest]) --highest;
    int winners = counts[3] + counts[4] + counts[5] + counts[6];
    return 2*std::min(highest,5) + 3*(winners >= 2);
}

inline std::vector<int> local(const Pool& pool, Rng& rng) {
    int n = static_cast<int>(pool.size());
    std::vector<int> chosen;
    std::vector<bool> used(n);
    while (chosen.size() < seats) {
        int i = index(rng,n);
        if (!used[i]) { used[i] = true; chosen.push_back(i); }
    }
    std::array<Mask,scenarios> outcomes{};
    std::array<std::array<unsigned char,scenarios>,seats> hits{};
    std::array<std::array<unsigned char,7>,scenarios> counts{};
    int current = 0;
    for (int j = 0; j < scenarios; ++j) {
        outcomes[j] = fair_draw(rng);
        for (int s = 0; s < seats; ++s) {
            auto match = __builtin_popcountll(outcomes[j] & pool[chosen[s]]);
            hits[s][j] = static_cast<unsigned char>(match);
            ++counts[j][match];
        }
        current += utility(counts[j]);
    }
    for (int step = 0; step < 120; ++step) {
        int s = index(rng,seats), candidate;
        do { candidate = index(rng,n); } while (used[candidate]);
        std::array<unsigned char,scenarios> proposed{};
        int total = 0;
        for (int j = 0; j < scenarios; ++j) {
            proposed[j] = static_cast<unsigned char>(__builtin_popcountll(pool[candidate] & outcomes[j]));
            auto trial = counts[j];
            --trial[hits[s][j]];
            ++trial[proposed[j]];
            total += utility(trial);
        }
        if (total <= current) continue;
        for (int j = 0; j < scenarios; ++j) {
            --counts[j][hits[s][j]];
            ++counts[j][proposed[j]];
        }
        used[chosen[s]] = false;
        used[candidate] = true;
        chosen[s] = candidate;
        hits[s] = proposed;
        current = total;
    }
    return chosen;
}

inline std::vector<int> lexicase(const Pool& pool, const Pool& hist, Rng& rng) {
    constexpr int environments = 8, span = 19;
    constexpr std::array<int,7> points{0,0,1,3,9,20,35};
    int start = static_cast<int>(hist.size()) - environments*span;
    int n = static_cast<int>(pool.size());
    std::vector<int> order(n), scores(n), chosen;
    std::iota(order.begin(),order.end(),0);
    std::shuffle(order.begin(),order.end(),rng);
    for (int seat = 0; seat < seats; ++seat) {
        std::vector<int> active(order.begin()+seat*n/seats,order.begin()+(seat+1)*n/seats);
        std::array<int,environments> stages{};
        std::iota(stages.begin(),stages.end(),0);
        std::shuffle(stages.begin(),stages.end(),rng);
        for (int stage : stages) {
            int best = -1;
            for (int id : active) {
                int sum = 0;
                for (int j = 0; j < span; ++j) {
                    sum += points[__builtin_popcountll(pool[id] & hist[start+stage*span+j])];
                }
                best = std::max(best,sum);
                scores[id] = sum;
            }
            active.erase(std::remove_if(active.begin(),active.end(),[&](int id) {
                return scores[id] < best-1;
            }),active.end());
            if (active.size() == 1) break;
        }
        chosen.push_back(active[index(rng,static_cast<int>(active.size()))]);
    }
    return chosen;
}

inline std::array<std::uint16_t,15> pair_ids(Mask game) {
    std::array<std::uint16_t,15> result{};
    std::array<int,6> balls{};
    for (int& ball : balls) {
        ball = __builtin_ctzll(game);
        game &= game-1;
    }
    int slot = 0;
    for (int b = 1; b < 6; ++b) for (int a = 0; a < b; ++a)
        result[slot++] = static_cast<std::uint16_t>(balls[b]*(balls[b]-1)/2+balls[a]);
    return result;
}

inline std::vector<int> walks(const Pool& pool, Rng& rng) {
    const int n = static_cast<int>(pool.size());
    std::vector<std::array<std::uint16_t,15>> edges(n);
    std::array<int,pairs+1> offset{};
    for (int i = 0; i < n; ++i) {
        edges[i] = pair_ids(pool[i]);
        for (auto edge : edges[i]) ++offset[edge+1];
    }
    std::partial_sum(offset.begin(),offset.end(),offset.begin());
    auto cursor = offset;
    std::vector<int> members(offset.back());
    for (int i = 0; i < n; ++i) for (auto edge : edges[i]) members[cursor[edge]++] = i;
    std::array<int,pairs> coverage{};
    std::vector<bool> used(n);
    std::vector<int> chosen;
    auto restart = [&]() {
        int id;
        do { id = index(rng,n); } while (used[id]);
        return id;
    };
    for (int seat = 0; seat < seats; ++seat) {
        int node = restart(), prev = -1, prev_edge = -1;
        std::array<int,pairs> revisits{};
        for (int step = 0; step < 12; ++step) {
            auto edges_here = edges[node];
            std::shuffle(edges_here.begin(),edges_here.end(),rng);
            int next = -1, via = -1, best = 1000;
            for (int edge : edges_here) {
                int value = 4*coverage[edge]+revisits[edge];
                if (edge == prev_edge || value >= best) continue;
                int size = offset[edge+1]-offset[edge];
                if (size < 2) continue;
                int pos = index(rng,size);
                for (int tried = 0; tried < size; ++tried) {
                    int neighbor = members[offset[edge]+pos];
                    if (neighbor != node && neighbor != prev && !used[neighbor]) {
                        next = neighbor; via = edge; best = value;
                        break;
                    }
                    if (++pos == size) pos = 0;
                }
                if (best == 0) break;
            }
            if (next < 0) {
                node = restart(); prev = -1; prev_edge = -1;
            } else {
                ++revisits[via];
                prev = node; node = next; prev_edge = via;
            }
        }
        used[node] = true;
        chosen.push_back(node);
        for (auto edge : edges[node]) ++coverage[edge];
    }
    return chosen;
}
} // namespace detail

inline std::vector<std::vector<int>> make(const std::vector<std::uint64_t>& pool,
                                          const std::vector<std::uint64_t>& hist,
                                          std::uint64_t seed) {
    using namespace detail;
    if (pool.size() != 12000 || hist.size() != 156)
        throw std::invalid_argument("expected 12000 candidates and 156 preceding draws");
    for (auto m : pool) if ((m >> 45) || __builtin_popcountll(m) != 6)
        throw std::invalid_argument("invalid 6/45 candidate");
    Rng local_rng(seed ^ 0xf22d683bfde07b63ULL), lex_rng(seed ^ 0xb8b8aad71ac9d0caULL),
        walk_rng(seed ^ 0xae54a84a836d805fULL);
    return {local(pool,local_rng),lexicase(pool,hist,lex_rng),walks(pool,walk_rng)};
}
} // namespace finalselect
