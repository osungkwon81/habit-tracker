#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <random>

namespace {
using Mask = std::uint64_t;
constexpr int methods = 20;
constexpr int simulations = 1024;
constexpr Mask seed = 0xfa487a858bb745b5ULL;

Mask fair_draw(std::mt19937_64& rng) {
    std::uniform_int_distribution<int> ball(0,44);
    Mask m = 0;
    while (__builtin_popcountll(m) < 6) m |= Mask{1} << ball(rng);
    return m;
}
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::array<std::array<int,methods>,simulations> tallies{};
    for (int r = 0; r < 250; ++r) {
        int draw = 0;
        if (!(std::cin >> draw) || draw != 1001+r) return 1;
        std::array<std::array<Mask,10>,methods> portfolios{};
        for (auto& slate : portfolios) {
            for (auto it = slate.begin(); it != slate.end(); ++it) {
                if (!(std::cin >> *it) || (*it >> 45) || __builtin_popcountll(*it) != 6 ||
                    std::find(slate.begin(),it,*it) != it) return 2;
            }
        }
        std::mt19937_64 rng(seed ^ (Mask(draw)*0x9e3779b97f4a7c15ULL));
        for (auto& row : tallies) {
            Mask main = fair_draw(rng);
            for (int i = 0; i < methods; ++i) {
                for (Mask ticket : portfolios[i]) {
                    if (__builtin_popcountll(ticket & main) >= 5) {
                        ++row[i];
                        break;
                    }
                }
            }
        }
    }
    for (const auto& row : tallies) {
        int highest = 0, winners = 0, total = 0;
        for (int n : row) {
            highest = std::max(highest,n);
            winners += n > 0;
            total += n;
        }
        std::cout << highest << ' ' << winners << ' ' << total << '\n';
    }
    return std::cout ? 0 : 3;
}
