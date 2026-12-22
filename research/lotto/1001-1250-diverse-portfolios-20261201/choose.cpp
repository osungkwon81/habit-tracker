#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
#include "direct.hpp"
#include "matching.hpp"
#include "network.hpp"
#include "rawpools.hpp"
#include "slates.hpp"
#include "tournament_archive.hpp"

using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
template<typename T>
void line(const std::vector<T>& values) {
    for (const auto v : values) std::cout << v << ' ';
    std::cout << '\n';
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    char mode;
    int draw;
    while (std::cin >> mode >> draw) {
        Pool past(156);
        for (auto& m : past) if (!(std::cin >> m)) return 1;
        const Mask seed = 0x1bcb86f52a9057ULL + Mask(draw)*1000003;
        if (mode == 'P') {
            Pool pool(12000);
            for (auto& m : pool) if (!(std::cin >> m)) return 1;
            auto targets = directbatch::make(past,seed);
            auto mapped = targetmap::all(targets,pool);
            auto slates = slatebatch::make(pool,past,seed ^ 0x8132fULL);
            auto network = netbatch::make(pool,past,seed ^ 0xf3c5dULL);
            std::cout << mode << ' ' << draw << '\n';
            for (const auto& g : targets) line(g);
            for (const auto& group : {mapped,slates,network})
                for (const auto& slots : group) line(slots);
            line(archived::tournament(pool,past));
        } else if (mode == 'U') {
            auto pools = rawbatch::make(past,seed ^ 0xfbc91ULL);
            if (pools.size() != 5) return 2;
            std::cout << mode << ' ' << draw << '\n';
            for (const auto& pool : pools) {
                line(pool);
                line(archived::tournament(pool,past));
            }
        } else return 3;
        std::cout.flush();
    }
    return std::cin.eof() ? 0 : 1;
}
