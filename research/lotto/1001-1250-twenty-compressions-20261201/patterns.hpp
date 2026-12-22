#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace pat20 {
using Mask = std::uint64_t;
using Six = std::array<int,6>;
struct Info {
    Six balls{}, ranks{};
    int digits = 0, residue = 0, sum = 0, span = 0;
};

inline Info inspect(Mask m) {
    Info info;
    std::array<int,3> mod3{};
    std::array<int,5> mod5{};
    for (int& b : info.balls) {
        b = __builtin_ctzll(m) + 1;
        m &= m - 1;
        ++mod3[b % 3];
        ++mod5[b % 5];
        info.digits |= 1 << (b % 10);
        info.sum += b;
    }
    info.span = info.balls.back() - info.balls.front();
    // Label the mod-3 classes, but use only the concentration profile of the mod-5 classes.
    std::sort(mod5.begin(), mod5.end());
    for (int c : mod3) info.residue = info.residue * 7 + c;
    for (int c : mod5) info.residue = info.residue * 7 + c;
    return info;
}

inline std::vector<int> digits(const std::vector<Info>& pool, const std::vector<Info>& hist) {
    std::array<int,11> freq{}, used{};
    for (const auto& h : hist) {
        for (int i = 0; i < 10; ++i) freq[i] += (h.digits >> i) & 1;
        freq[10] += __builtin_popcount(static_cast<unsigned>(h.digits)) < 6;
    }
    int n = static_cast<int>(hist.size());
    std::vector<int> chosen;
    std::vector<bool> taken(pool.size());
    for (int slot = 1; slot <= 10; ++slot) {
        std::array<int,11> cost{};
        for (int i = 0; i < 11; ++i)
            cost[i] = 2*(n*used[i] - slot*freq[i]) + n;
        std::array<int,1024> costs{};
        for (unsigned mask = 1; mask < costs.size(); ++mask)
            costs[mask] = costs[mask & (mask-1)] + cost[__builtin_ctz(mask)];
        for (unsigned mask = 1; mask < costs.size(); ++mask)
            if (__builtin_popcount(mask) < 6) costs[mask] += cost[10];
        int best = -1;
        for (int i = 0; i < static_cast<int>(pool.size()); ++i)
            if (!taken[i] && (best < 0 || costs[pool[i].digits] < costs[pool[best].digits])) best = i;
        chosen.push_back(best);
        taken[best] = true;
        for (int i = 0; i < 10; ++i) used[i] += (pool[best].digits >> i) & 1;
        used[10] += __builtin_popcount(static_cast<unsigned>(pool[best].digits)) < 6;
    }
    return chosen;
}

inline std::vector<int> residue(const std::vector<Info>& pool, const std::vector<Info>& hist) {
    struct Bin { int raw = 0, past = 0, first = -1; };
    std::unordered_map<int,Bin> bins;
    for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
        auto& b = bins[pool[i].residue];
        if (!b.raw++) b.first = i;
    }
    for (const auto& h : hist) ++bins[h.residue].past;
    std::vector<Bin> available;
    for (const auto& entry : bins)
        if (entry.second.raw) available.push_back(entry.second);
    // Rank by observed / expected, regularized by two expected and two observed instances.
    auto numer = [&](const Bin& b) { return 2LL + b.past; };
    auto denom = [&](const Bin& b) { return 2LL * pool.size() + 1LL * hist.size() * b.raw; };
    std::sort(available.begin(), available.end(), [&](const Bin& a, const Bin& b) {
        auto x = numer(a)*denom(b), y = numer(b)*denom(a);
        return x != y ? x > y : a.first < b.first;
    });
    std::vector<int> chosen;
    for (const auto& b : available) {
        chosen.push_back(b.first);
        if (chosen.size() == 10) break;
    }
    for (int i = 0; chosen.size() < 10; ++i)
        if (std::find(chosen.begin(), chosen.end(), i) == chosen.end()) chosen.push_back(i);
    return chosen;
}

inline std::vector<int> rank_quantile(std::vector<Info>& pool, std::vector<Info>& hist) {
    std::array<std::array<int,46>,6> ranks{};
    for (const auto& h : hist)
        for (int j = 0; j < 6; ++j) ++ranks[j][h.balls[j]];
    for (auto& row : ranks) {
        int prev = 0;
        for (int& count : row) {
            const int f = count;
            count = 2*prev + f;
            prev += f;
        }
    }
    for (auto* group : {&hist, &pool})
        for (auto& h : *group)
            for (int j = 0; j < 6; ++j) h.ranks[j] = ranks[j][h.balls[j]];
    std::vector<int> order(hist.size());
    std::iota(order.begin(), order.end(), 0);
    auto sum = [&](int i) { return std::accumulate(hist[i].ranks.begin(),hist[i].ranks.end(),0); };
    std::stable_sort(order.begin(),order.end(),[&](int i,int j){return sum(i)<sum(j);});
    std::vector<int> result;
    std::vector<bool> taken(pool.size());
    for (int slot = 0; slot < 10; ++slot) {
        const int from = slot*order.size()/10, to = (slot+1)*order.size()/10, width = to-from;
        Six total{};
        for (int i = from; i < to; ++i)
            for (int j = 0; j < 6; ++j) total[j] += hist[order[i]].ranks[j];
        int medoid = -1, least = std::numeric_limits<int>::max();
        for (int i = from; i < to; ++i) {
            int cost = 0;
            for (int j = 0; j < 6; ++j) {
                const int d = width*hist[order[i]].ranks[j] - total[j];
                cost += d*d;
            }
            if (cost < least) { least = cost; medoid = order[i]; }
        }
        int best = -1;
        least = std::numeric_limits<int>::max();
        for (int i = 0; i < static_cast<int>(pool.size()); ++i) {
            if (taken[i]) continue;
            int cost = 0;
            for (int j = 0; j < 6; ++j) {
                const int d = hist[medoid].ranks[j] - pool[i].ranks[j];
                cost += d*d;
            }
            if (cost < least) { least = cost; best = i; }
        }
        result.push_back(best);
        taken[best] = true;
    }
    return result;
}

inline std::vector<int> repeat_state(const std::vector<Mask>& pool, const std::vector<Mask>& hist) {
    int last = __builtin_popcountll(hist.back() & hist[hist.size()-2]);
    std::array<int,7> freq{}, conditional{}, seats{};
    for (int i = 1; i < static_cast<int>(hist.size()); ++i) {
        int next = __builtin_popcountll(hist[i] & hist[i-1]);
        ++freq[next];
        if (i >= 2 && __builtin_popcountll(hist[i-1] & hist[i-2]) == last) ++conditional[next];
    }
    std::array<int,7> weights{};
    std::array<std::vector<int>,7> bins;
    for (int i = 0; i < 7; ++i)
        weights[i] = conditional[i]*static_cast<int>(hist.size()-1)+10*freq[i];
    for (int i = 0; i < static_cast<int>(pool.size()); ++i)
        bins[__builtin_popcountll(pool[i] & hist.back())].push_back(i);
    std::vector<int> result;
    for (int slot = 0; slot < 10; ++slot) {
        int best = -1;
        for (int i = 0; i < 7; ++i) {
            if (seats[i] == static_cast<int>(bins[i].size())) continue;
            if (best < 0 || weights[i]*(seats[best]+1)>weights[best]*(seats[i]+1)) best = i;
        }
        result.push_back(bins[best][seats[best]++]);
    }
    return result;
}

inline std::vector<int> sum_dynamics(const std::vector<Info>& pool, const std::vector<Info>& hist) {
    auto dist = [](const Info& a, const Info& b) {
        int d = a.sum-b.sum, r = a.span-b.span;
        return d*d+16*r*r;
    };
    std::vector<int> times(hist.size()-1);
    std::iota(times.begin(),times.end(),0);
    std::sort(times.begin(),times.end(),[&](int i,int j) {
        int di=dist(hist[i],hist.back()), dj=dist(hist[j],hist.back());
        return di!=dj ? di<dj : i>j;
    });
    times.resize(30);
    std::sort(times.begin(),times.end(),[&](int i,int j) {
        auto& a=hist[i+1]; auto& b=hist[j+1];
        if (a.sum != b.sum) return a.sum<b.sum;
        return a.span != b.span ? a.span<b.span : i>j;
    });
    std::vector<int> result;
    std::vector<bool> taken(pool.size());
    for (int t=1; t<30; t+=3) {
        auto& target=hist[times[t]+1];
        int best=-1, least=std::numeric_limits<int>::max();
        for (int i=0; i<static_cast<int>(pool.size()); ++i) {
            if (taken[i]) continue;
            int cost=dist(pool[i],target);
            if (cost<least) { least=cost; best=i; }
        }
        result.push_back(best);
        taken[best]=true;
    }
    return result;
}

inline std::vector<std::vector<int>> select(const std::vector<Mask>& pool, const std::vector<Mask>& hist) {
    if (pool.size()<10 || hist.size()!=156) throw std::invalid_argument("patterns require a full history window and ten candidates");
    std::vector<Info> candidates, history;
    candidates.reserve(pool.size()); history.reserve(hist.size());
    for (auto game : pool) candidates.push_back(inspect(game));
    for (auto game : hist) history.push_back(inspect(game));
    return {digits(candidates,history),residue(candidates,history),rank_quantile(candidates,history),
            repeat_state(pool,hist),sum_dynamics(candidates,history)};
}
}
