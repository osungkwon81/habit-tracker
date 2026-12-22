// Input per case: round, case name, then 12000 distinct raw game masks in order.
// Output: round, case name, ten selected masks, then the size of their union within the raw pool.
#include <algorithm>
#include <array>
#include <cstdint>
#include <exception>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

namespace {
using Mask = std::uint64_t;
constexpr int BallCount = 45;
constexpr int GameSize = 6;
constexpr int PoolSize = 12000;
constexpr int FinalSize = 10;
using Keys = std::array<int, GameSize>;
using Choose = std::array<std::array<int, GameSize>, BallCount + 1>;

Choose makeChoose() {
    Choose table{};
    table[0][0] = 1;
    for (int n = 1; n <= BallCount; ++n) {
        table[n][0] = 1;
        for (int k = 1; k < GameSize; ++k) {
            table[n][k] = table[n - 1][k] + table[n - 1][k - 1];
        }
    }
    return table;
}

const Choose choose = makeChoose();

Keys fiveSubsetKeys(Mask mask) {
    std::array<int, GameSize> balls;
    for (int i = 0; i < GameSize; ++i) {
        balls[i] = __builtin_ctzll(mask);
        mask &= mask - 1;
    }
    Keys keys{};
    for (int removed = 0; removed < GameSize; ++removed) {
        int position = 1;
        for (int i = 0; i < GameSize; ++i) {
            if (i != removed) keys[removed] += choose[balls[i]][position++];
        }
    }
    return keys;
}

struct Pool {
    std::vector<Mask> games = std::vector<Mask>(PoolSize);
    std::vector<Keys> keys = std::vector<Keys>(PoolSize);
    std::vector<int> heads = std::vector<int>(choose[BallCount][GameSize - 1], -1);
    std::vector<int> next = std::vector<int>(PoolSize * GameSize);
    std::vector<int> gain = std::vector<int>(PoolSize, 1);

    void read() {
        std::unordered_set<Mask> seen;
        seen.reserve(PoolSize);
        for (int slot = 0; slot < PoolSize; ++slot) {
            Mask mask;
            if (!(std::cin >> mask) || (mask >> BallCount) != 0 ||
                __builtin_popcountll(mask) != GameSize || !seen.insert(mask).second) {
                throw std::runtime_error("Expected 12000 unique 45-bit masks with six balls each");
            }
            games[slot] = mask;
            keys[slot] = fiveSubsetKeys(mask);
            for (int i = 0; i < GameSize; ++i) {
                const int key = keys[slot][i];
                // Distinct six-ball games share at most one five-ball subset.
                for (int entry = heads[key]; entry != -1; entry = next[entry]) {
                    ++gain[entry / GameSize];
                    ++gain[slot];
                }
                const int entry = GameSize * slot + i;
                next[entry] = heads[key];
                heads[key] = entry;
            }
        }
    }

    template<class Visit>
    void forEachNeighbor(int slot, Visit visit) const {
        visit(slot);
        for (int key : keys[slot]) {
            for (int entry = heads[key]; entry != -1; entry = next[entry]) {
                const int neighbor = entry / GameSize;
                if (neighbor != slot) visit(neighbor);
            }
        }
    }

    void select(int round, const std::string& name) {
        std::vector<bool> covered(PoolSize), selected(PoolSize);
        std::array<int, FinalSize> picks;
        int total = 0;
        for (int& pick : picks) {
            int best = -1;
            for (int i = 0; i < PoolSize; ++i) {
                if (!selected[i] && (best == -1 || gain[i] > gain[best])) best = i;
            }
            pick = best;
            selected[best] = true;
            const int expectedGain = gain[best];
            int added = 0;
            forEachNeighbor(best, [&](int target) {
                if (covered[target]) return;
                covered[target] = true;
                ++added;
                // Each candidate covering this target loses exactly one unit of future gain.
                forEachNeighbor(target, [&](int candidate) { --gain[candidate]; });
            });
            if (added != expectedGain) throw std::runtime_error("Marginal coverage mismatch");
            total += added;
        }
        int verified = 0;
        for (Mask game : games) {
            const bool represented = std::any_of(picks.begin(), picks.end(), [&](int slot) {
                return __builtin_popcountll(game & games[slot]) >= GameSize - 1;
            });
            verified += represented;
        }
        if (verified != total) throw std::runtime_error("Final coverage mismatch");
        std::cout << round << ' ' << name;
        for (int slot : picks) std::cout << ' ' << games[slot];
        std::cout << ' ' << total << '\n' << std::flush;
        if (!std::cout) throw std::runtime_error("Output failed");
    }
};
}  // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int round = 0;
    std::string name;
    try {
        while (std::cin >> round) {
            if (!(std::cin >> name)) throw std::runtime_error("Missing case name");
            Pool pool;
            pool.read();
            pool.select(round, name);
        }
        if (!std::cin.eof()) throw std::runtime_error("Invalid round header");
    } catch (const std::exception& error) {
        std::cerr << "Round " << round << " case " << name << ": " << error.what() << '\n';
        return 1;
    }
}
