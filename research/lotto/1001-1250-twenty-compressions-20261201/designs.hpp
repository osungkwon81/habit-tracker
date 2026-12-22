#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <numeric>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace design20 {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Balls = std::array<int, 6>;
using Slots = std::vector<int>;

inline int count(Mask x) { return __builtin_popcountll(x); }

inline Slots medoids(const Pool& pool, const std::vector<Balls>& balls) {
    const int n = static_cast<int>(pool.size());
    Slots centers(10), cluster(n);
    for (int k = 0; k < 10; ++k) centers[k] = (2*k + 1)*n/20;
    for (int round = 0; round < 3; ++round) {
        std::array<std::array<int, 45>, 10> membership{};
        for (int i = 0; i < n; ++i) {
            int best = -1;
            for (int k = 0; k < 10; ++k) {
                const int hits = count(pool[i] & pool[centers[k]]);
                if (hits > best) {
                    best = hits;
                    cluster[i] = k;
                }
            }
            for (int b : balls[i]) ++membership[cluster[i]][b];
        }
        std::array<int, 10> best;
        best.fill(-1);
        for (int i = 0; i < n; ++i) {
            const int k = cluster[i];
            int score = 0;
            for (int b : balls[i]) score += membership[k][b];
            if (score > best[k]) {
                best[k] = score;
                centers[k] = i;
            }
        }
    }
    return centers;
}

inline Slots sliced(const std::vector<Balls>& balls) {
    constexpr int axes = 8;
    const int n = static_cast<int>(balls.size());
    std::array<std::array<int, 45>, axes> directions{};
    std::uint32_t seed = 0x319371f7U;
    for (auto& axis : directions) for (int& w : axis) {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        w = static_cast<int>(seed % 11) - 5;
    }
    std::vector<std::array<unsigned char, axes>> bins(n);
    for (int a = 0; a < axes; ++a) {
        std::array<int, 61> counts{}, deciles{};
        for (int i = 0; i < n; ++i) {
            int v = 30;
            for (int b : balls[i]) v += directions[a][b];
            ++counts[v];
            bins[i][a] = static_cast<unsigned char>(v);
        }
        int low = 0;
        for (int v = 0; v < 61; ++v) {
            deciles[v] = std::min(9, (2*low + counts[v])*5/n);
            low += counts[v];
        }
        for (auto& row : bins) row[a] = static_cast<unsigned char>(deciles[row[a]]);
    }
    std::array<std::array<int, 10>, axes> covered{};
    Slots result;
    std::vector<bool> selected(n);
    for (int s = 0; s < 10; ++s) {
        int best = -1, highest = -10000;
        for (int i = 0; i < n; ++i) {
            if (selected[i]) continue;
            int score = 0;
            for (int a = 0; a < axes; ++a) {
                const int hits = covered[a][bins[i][a]];
                score += hits == 0 ? 100 : -hits;
            }
            if (score > highest) { highest = score; best = i; }
        }
        result.push_back(best);
        selected[best] = true;
        for (int a = 0; a < axes; ++a) ++covered[a][bins[best][a]];
    }
    return result;
}

inline Slots splitPairs(const Pool& pool) {
    const int n = static_cast<int>(pool.size());
    constexpr Mask low = (Mask{1}<<22)-1;
    constexpr Mask high = ((Mask{1}<<45)-1) ^ low;
    const std::array<Mask,2> half{low, high};
    std::array<std::unordered_map<Mask,int>,2> frequencies;
    for (int h = 0; h < 2; ++h) for (auto m : pool) ++frequencies[h][m & half[h]];
    Slots result;
    std::vector<bool> selected(n);
    Mask used = 0;
    for (int pair = 0; pair < 5; ++pair) {
        const int h = pair%2;
        const Mask shared = half[h], free = half[1-h];
        int anchor = -1;
        std::array<int,4> top{-1, -1, -1, -1};
        for (int i = 0; i < n; ++i) {
            if (selected[i]) continue;
            Mask sig = pool[i] & shared;
            const int size = count(sig);
            const int support = frequencies[h].at(sig);
            const std::array<int,4> value{
                int(size >= 2 && size <= 4 && support >= 2),
                count(pool[i] & ~used), -std::abs(size-3), support
            };
            if (anchor < 0 || value > top) { anchor = i; top = value; }
        }
        selected[anchor] = true;
        result.push_back(anchor);
        --frequencies[0].at(pool[anchor] & low);
        --frequencies[1].at(pool[anchor] & high);
        int companion = -1;
        std::array<int,3> best{};
        for (int i = 0; i < n; ++i) {
            if (selected[i]) continue;
            const auto diff = pool[i] ^ pool[anchor];
            const std::array<int,3> value{-count(diff & shared), -count(pool[i] & pool[anchor] & free),
                                          count(pool[i] & ~(used | pool[anchor]))};
            if (companion < 0 || value > best) { companion = i; best = value; }
        }
        selected[companion] = true;
        result.push_back(companion);
        --frequencies[0].at(pool[companion] & low);
        --frequencies[1].at(pool[companion] & high);
        used |= pool[anchor] | pool[companion];
    }
    return result;
}

inline std::vector<Slots> select(const Pool& pool, const Pool&) {
    const int n = static_cast<int>(pool.size());
    if (n < 10) throw std::invalid_argument("design20 requires at least ten original candidates");
    std::vector<Balls> balls(n);
    std::vector<std::array<int,20>> triples(n);
    std::array<int,14190> frequency{};
    for (int i = 0; i < n; ++i) {
        Mask mask = pool[i];
        if (count(mask) != 6 || (mask >> 45)) throw std::invalid_argument("invalid lotto mask");
        for (int& b : balls[i]) { b = __builtin_ctzll(mask); mask &= mask-1; }
        int t = 0;
        for (int k = 2; k < 6; ++k) for (int j = 1; j < k; ++j) {
            int b = balls[i][j], c = balls[i][k];
            int prefix = c*(c-1)*(c-2)/6 + b*(b-1)/2;
            for (int a = 0; a < j; ++a) {
                const int id = prefix + balls[i][a];
                triples[i][t++] = id;
                ++frequency[id];
            }
        }
    }
    Slots order(n), rarity(n), density(n);
    std::iota(order.begin(), order.end(), 0);
    std::array<int,14190> inverse{};
    for (int id = 0; id < 14190; ++id) if (frequency[id]) inverse[id] = 1000000/frequency[id];
    for (int i = 0; i < n; ++i) for (int id : triples[i]) {
        rarity[i] += inverse[id];
        density[i] += frequency[id];
    }
    std::sort(order.begin(), order.end(), [&](int a, int b) {
        return rarity[a] != rarity[b] ? rarity[a] > rarity[b] : a < b;
    });
    Slots rare;
    std::vector<bool> chosen(n);
    std::array<bool,14190> usedTriple{};
    for (int k = 0; k < 10; ++k) {
        int best = -1, fewest = 21;
        for (int i : order) {
            if (chosen[i]) continue;
            int repeated = 0;
            for (int id : triples[i]) repeated += usedTriple[id];
            if (repeated < fewest) { fewest = repeated; best = i; }
            if (repeated == 0) break;
        }
        chosen[best] = true;
        rare.push_back(best);
        for (int id : triples[best]) usedTriple[id] = true;
    }
    std::sort(order.begin(), order.end(), [&](int a, int b) {
        return density[a] != density[b] ? density[a] < density[b] : a < b;
    });
    Slots edges;
    std::fill(chosen.begin(), chosen.end(), false);
    for (int pct : {2,98,8,92,20,80,42,58,48,52}) {
        const int center = pct*(n-1)/100, radius = std::max(1,n/100);
        int best = -1;
        std::array<int,3> top{};
        auto consider = [&](int pos) {
            int i = order[pos];
            if (chosen[i]) return;
            int overlap = 0;
            for (int other : edges) overlap = std::max(overlap,count(pool[i]&pool[other]));
            const std::array<int,3> value{-overlap, -std::abs(pos-center), -i};
            if (best < 0 || value > top) { top = value; best = i; }
        };
        for (int pos = std::max(0,center-radius); pos <= std::min(n-1,center+radius); ++pos) consider(pos);
        if (best < 0) for (int pos = 0; pos < n; ++pos) consider(pos);
        edges.push_back(best);
        chosen[best] = true;
    }
    return {medoids(pool, balls), sliced(balls), splitPairs(pool), rare, edges};
}
} // namespace design20
