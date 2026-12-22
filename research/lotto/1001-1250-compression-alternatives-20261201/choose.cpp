#include <cstdint>
#include <iostream>
#include <vector>

#include "scenario.hpp"
#include "shape.hpp"
#include "structural.hpp"

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw, weight;
    while (std::cin >> draw >> weight) {
        std::vector<std::uint64_t> history(156), pool(12000);
        for (auto& game : history) if (!(std::cin >> game)) return 1;
        for (auto& game : pool) if (!(std::cin >> game)) return 1;
        std::cout << draw << ' ' << weight;
        for (auto method : {analogue, paircover, marginal, consensus, shape}) {
            auto slots = method(pool, history);
            if (slots.size() != 10) return 2;
            for (auto index : slots) std::cout << ' ' << index;
        }
        std::cout << std::endl;
    }
    return std::cin.eof() ? 0 : 1;
}
