#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
#include "policies.hpp"
#include "selectors.hpp"
#include "sources.hpp"
#include "tournament_archive.hpp"

using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Picks = std::vector<int>;

template<class T>
void print_line(const std::vector<T>& row) {
    for (const auto& v : row) std::cout << v << ' ';
    std::cout << '\n';
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw, rep;
    Mask focus, seed;
    while (std::cin >> draw >> rep >> focus >> seed) {
        Pool history(156);
        for (auto& m : history) if (!(std::cin >> m)) return 1;
        std::vector<Pool> pools(2,Pool(12000));
        for (auto& pool : pools) for (auto& m : pool) if (!(std::cin >> m)) return 1;
        for (auto& pool : finalsource::make(history,focus,seed ^ 0x734aae29ULL))
            pools.push_back(std::move(pool));
        if (pools.size()!=6) return 2;
        std::cout << draw << ' ' << rep << '\n';
        // Common selection randomness by draw/rep, without a source-specific offset.
        std::mt19937_64 rng(seed ^ 0x87245ULL);
        Picks random(12000);
        std::iota(random.begin(),random.end(),0);
        std::shuffle(random.begin(),random.end(),rng);
        random.resize(10);
        for (int i=0; i<6; ++i) {
            const auto& pool=pools[i];
            if (pool.size()!=12000) return 3;
            if (i>=2) print_line(pool);
            auto a=finalselect::make(pool,history,seed ^ 0x419f3ULL);
            auto b=finalpolicy::make(pool,history,seed ^ 0x41ba77ULL);
            if (a.size()!=3 || b.size()!=2) return 4;
            for (auto group : {&a,&b}) for (const auto& picks : *group) print_line(picks);
            print_line(archived::tournament(pool,history));
            print_line(random);
        }
        std::cout.flush();
    }
    return std::cin.eof() ? 0 : 5;
}
