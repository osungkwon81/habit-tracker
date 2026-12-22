#define main previous_experiment_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main

int main() {
    tables();
    int row;
    while (std::cin >> row) {
        Set games;
        for (auto& g : games) if (!(std::cin >> g) || bits(g) != 6 || g > full) return 2;
        const int covered = Layout(games).covered;
        if (row == 1001 || row == 1253) assert(covered == exhaustive(games));
        std::cout << covered << '\n';
    }
    return std::cin.eof() ? 0 : 2;
}
