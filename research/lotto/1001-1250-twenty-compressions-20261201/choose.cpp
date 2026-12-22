#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
#include "designs.hpp"
#include "patterns.hpp"
#include "signals.hpp"

namespace {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Ticket = std::array<int,6>;
using Decoded = std::vector<Ticket>;
using Indices = std::vector<int>;
using Results = std::vector<Indices>;

Decoded decode(const Pool& masks) {
    Decoded out(masks.size());
    for (size_t i = 0; i < masks.size(); ++i) {
        auto m = masks[i];
        for (int& v : out[i]) { v = __builtin_ctzll(m); m &= m-1; }
    }
    return out;
}

Indices descending(const std::vector<int>& scores) {
    Indices order(scores.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](int a, int b) {
        return scores[a] != scores[b] ? scores[a] > scores[b] : a < b;
    });
    return order;
}

std::mt19937_64 seeded(const Pool& history, Mask seed) {
    for (auto mask : history) seed = (seed ^ mask) * 1099511628211ULL;
    return std::mt19937_64(seed);
}

Indices bootstrap(const Decoded& tickets, const Decoded& history, std::mt19937_64 rng) {
    Indices picks;
    std::vector<bool> used(tickets.size());
    for (int seat = 0; seat < 10; ++seat) {
        std::array<int,45> freq{};
        for (int block = 0; block < 6; ++block) {
            int start = std::uniform_int_distribution<int>(0,history.size()-1)(rng);
            for (int j = 0; j < 26; ++j)
                for (auto n : history[(start+j)%history.size()]) ++freq[n];
        }
        int best = -1, high = -1;
        for (size_t i = 0; i < tickets.size(); ++i) {
            if (used[i]) continue;
            int score = 0;
            for (int n : tickets[i]) score += freq[n];
            if (score > high) { high = score; best = i; }
        }
        picks.push_back(best);
        used[best] = true;
    }
    return picks;
}

Indices tree(const Decoded& tickets, const Decoded& history) {
    std::array<std::array<int,45>,45> joint{}, dist{};
    for (const auto& game : history)
        for (int a : game) for (int b : game) if (a != b) ++joint[a][b];
    for (int n = 0; n < 45; ++n) {
        dist[n].fill(46);
        dist[n][n] = 0;
    }
    std::array<bool,45> in{};
    in[0] = true;
    for (int step = 1; step < 45; ++step) {
        int u = 0, v = -1, best = -1;
        for (int a = 0; a < 45; ++a) if (in[a])
            for (int b = 0; b < 45; ++b) if (!in[b] && joint[a][b] > best) {
                u = a; v = b; best = joint[a][b];
            }
        in[v] = true;
        dist[u][v] = dist[v][u] = 1;
    }
    for (int k = 0; k < 45; ++k) for (int i = 0; i < 45; ++i) for (int j = 0; j < 45; ++j)
        dist[i][j] = std::min(dist[i][j], dist[i][k] + dist[k][j]);
    std::vector<int> scores(tickets.size()), centres(tickets.size());
    for (size_t i = 0; i < tickets.size(); ++i) {
        int min_sum = 300;
        for (int a : tickets[i]) {
            int total = 0;
            for (int b : tickets[i]) total += dist[a][b];
            scores[i] -= total;
            if (total < min_sum) { min_sum = total; centres[i] = a; }
        }
    }
    std::array<bool,45> taken{};
    Indices result;
    auto order = descending(scores);
    for (int i : order) if (!taken[centres[i]]) {
        taken[centres[i]] = true;
        result.push_back(i);
        if (result.size() == 10) break;
    }
    for (int i : order) {
        if (result.size() == 10) break;
        if (std::find(result.begin(), result.end(), i) == result.end()) result.push_back(i);
    }
    return result;
}

Indices orderedChain(const Decoded& tickets, const Decoded& history) {
    std::array<std::array<int,45>,6> counts{};
    std::array<std::array<std::array<int,45>,45>,5> pairs{}, logp{};
    for (const auto& game : history) {
        for (int k = 0; k < 6; ++k) ++counts[k][game[k]];
        for (int k = 0; k < 5; ++k) ++pairs[k][game[k]][game[k+1]];
    }
    std::array<int,45> first{};
    for (int a = 0; a < 45; ++a) {
        first[a] = std::lround(1000*std::log((counts[0][a]+1.)/(history.size()+45.)));
        for (int k = 0; k < 5; ++k) for (int b = a+1; b < 45; ++b) {
            double prior = (counts[k+1][b]+1.)/(history.size()+45.);
            double p = (pairs[k][a][b]+20*prior)/(counts[k][a]+20.);
            logp[k][a][b] = std::lround(1000*std::log(p));
        }
    }
    std::vector<int> scores(tickets.size());
    for (size_t i = 0; i < tickets.size(); ++i) {
        const auto& g = tickets[i];
        scores[i] = first[g[0]];
        for (int k = 0; k < 5; ++k) scores[i] += logp[k][g[k]][g[k+1]];
    }
    auto order = descending(scores);
    std::array<bool,45*45> seen{};
    Indices result;
    for (int i : order) {
        int key = tickets[i].front()*45 + tickets[i].back();
        if (seen[key]) continue;
        seen[key] = true;
        result.push_back(i);
        if (result.size() == 10) break;
    }
    return result;
}

Indices tournament(const Pool& pool, const Pool& history) {
    Indices picks;
    std::vector<int> scores(pool.size());
    for (int group = 0; group < 10; ++group) {
        Indices active;
        for (int i = group; i < static_cast<int>(pool.size()); i += 10) active.push_back(i);
        for (int block = 0; block < 4; ++block) {
            for (int i : active) {
                int points = 0;
                for (int j = 39*block; j < 39*(block+1); ++j) {
                    int hits = __builtin_popcountll(pool[i] & history[j]);
                    points += hits >= 3 ? (hits*(hits-1)*(hits-2))/6 : 0;
                }
                scores[i] = points;
            }
            int keep = block == 3 ? 1 : (static_cast<int>(active.size())+3)/4;
            std::partial_sort(active.begin(), active.begin()+keep, active.end(), [&](int a,int b) {
                return scores[a] != scores[b] ? scores[a] > scores[b] : a < b;
            });
            active.resize(keep);
        }
        picks.push_back(active[0]);
    }
    return picks;
}

Indices inverse(const Decoded& tickets, std::mt19937_64 rng) {
    std::array<int,45> count{};
    for (const auto& t : tickets) for (int a : t) ++count[a];
    std::vector<double> keys(tickets.size());
    Indices order(tickets.size());
    std::iota(order.begin(), order.end(), 0);
    for (size_t i = 0; i < tickets.size(); ++i) {
        double inverse_weight = 1.;
        for (int a : tickets[i]) inverse_weight *= (1.+count[a])/tickets.size();
        double u = ((rng() >> 12) + 0.5) / 4503599627370496.0;
        keys[i] = -std::log(u) * inverse_weight;
    }
    std::partial_sort(order.begin(), order.begin()+10, order.end(), [&](int a,int b) {
        return keys[a] != keys[b] ? keys[a] < keys[b] : a < b;
    });
    order.resize(10);
    return order;
}
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw, weight;
    while (std::cin >> draw >> weight) {
        Pool h(156), p(12000);
        for (auto& m : h) if (!(std::cin >> m)) return 1;
        for (auto& m : p) if (!(std::cin >> m)) return 1;
        auto tickets = decode(p), past = decode(h);
        Results extra = {bootstrap(tickets,past,seeded(h,0xcc925a7eULL)), tree(tickets,past),
                         orderedChain(tickets,past), tournament(p,h), inverse(tickets,seeded(h,0x349bba51ULL))};
        std::cout << draw << ' ' << weight;
        for (auto& group : {sig20::select(p,h), design20::select(p,h), pat20::select(p,h), extra}) {
            if (group.size() != 5) return 2;
            for (const auto& seats : group) {
                if (seats.size() != 10) return 3;
                for (int i : seats) std::cout << ' ' << i;
            }
        }
        std::cout << std::endl;
    }
    return std::cin.eof() ? 0 : 1;
}
