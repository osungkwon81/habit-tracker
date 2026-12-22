#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <random>

namespace {
using Mask = std::uint64_t;
constexpr int methods = 30;
constexpr int seeds = 3;
constexpr int simulations = 1024;
constexpr Mask experiment_seed = 0x872af091fbdae352ULL;
using Batch = std::array<Mask,10>;
using Portfolios = std::array<std::array<Batch,seeds>,methods>;
using Counts = std::array<std::array<int,seeds>,methods>;

Mask draw_main(std::mt19937_64& rng) {
    constexpr Mask cutoff = (Mask{0} - 45) % 45;
    Mask result = 0;
    while (__builtin_popcountll(result) < 6) {
        Mask x = rng();
        if (x >= cutoff) result |= Mask{1} << (x % 45);
    }
    return result;
}

bool receive(Portfolios& portfolios) {
    for (auto& method : portfolios) for (auto& batch : method) {
        for (auto slot = batch.begin(); slot != batch.end(); ++slot) {
            if (!(std::cin >> *slot) || (*slot >> 45) || __builtin_popcountll(*slot) != 6 ||
                std::find(batch.begin(),slot,*slot) != slot) return false;
        }
    }
    return true;
}
} // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::array<Counts,simulations> totals{};
    for (int draw = 1001; draw <= 1250; ++draw) {
        int found;
        Portfolios data;
        if (!(std::cin >> found) || found != draw || !receive(data)) return 1;
        std::mt19937_64 rng(experiment_seed ^ (Mask(draw)*0x9e3779b97f4a7c15ULL));
        for (auto& counts : totals) {
            const Mask main = draw_main(rng);
            for (int m = 0; m < methods; ++m) for (int s = 0; s < seeds; ++s) {
                for (Mask ticket : data[m][s]) {
                    if (__builtin_popcountll(ticket & main) >= 5) {
                        ++counts[m][s];
                        break;
                    }
                }
            }
        }
    }
    for (const auto& counts : totals) {
        int max_hits = 0, repeated = 0, any = 0;
        for (const auto& per_seed : counts) {
            int total = 0, positive_seeds = 0;
            for (int n : per_seed) {
                total += n;
                positive_seeds += n > 0;
            }
            max_hits = std::max(max_hits,total);
            repeated += positive_seeds >= 2;
            any += positive_seeds > 0;
        }
        std::cout << max_hits << ' ' << repeated << ' ' << any << '\n';
    }
    return std::cout ? 0 : 2;
}
