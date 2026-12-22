#include <algorithm>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
#include "sources.hpp"
#include "tournament_archive.hpp"
#include "additional.hpp"
#include "coverage.hpp"
#include "evidence.hpp"
#include "portfolios.hpp"

using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Picks = std::vector<int>;

template<typename T> void line(const std::vector<T>& data) {
    for (auto value : data) std::cout << value << ' ';
    std::cout << '\n';
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw,rep;
    Mask focus,seed;
    while (std::cin >> draw >> rep >> focus >> seed) {
        Pool history(156);
        for (auto& m : history) if (!(std::cin >> m)) return 1;
        std::vector<Pool> pools(2,Pool(12000));
        for (auto& pool : pools) for (auto& m : pool) if (!(std::cin >> m)) return 1;
        for (auto& pool : finalsource::make(history,focus,seed ^ 0x734aae29ULL))
            pools.push_back(std::move(pool));
        for (auto& pool : hsource::make(history,focus,seed ^ 0xa47b395eULL))
            pools.push_back(std::move(pool));
        if (pools.size()!=10) return 2;
        std::mt19937_64 rng(seed ^ 0x87245ULL);
        Picks random(12000);
        std::iota(random.begin(),random.end(),0);
        std::shuffle(random.begin(),random.end(),rng);
        random.resize(10);
        std::cout << draw << ' ' << rep << '\n';
        for (int i=0;i<10;++i) {
            const auto& p=pools[i];
            if (p.size()!=12000) return 3;
            if (i>=2) line(p);
            auto a=hcover::make(p,history,seed ^ 0xd3082ULL);
            auto b=hevidence::make(p,history,seed ^ 0xecc55ULL);
            auto c=hport::make(p,history,seed ^ 0xbbbdaULL);
            if (a.size()!=4 || b.size()!=3 || c.size()!=3) return 4;
            for (auto groups : {&a,&b,&c}) for (const auto& s : *groups) line(s);
            line(archived::tournament(p,history));
            line(random);
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:5;
}
