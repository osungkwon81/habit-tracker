// One input round: round, 12000 masks, 12000 (zero-based slot, proposed mask) pairs.
// One output round: round, before, after, accepted, duplicate proposals; then the final slots.
#include <array>
#include <cstdint>
#include <exception>
#include <iostream>
#include <stdexcept>
#include <unordered_set>
#include <vector>

namespace {
constexpr int balls = 45;
constexpr int picks = 6;
constexpr int poolSize = 12000;
constexpr int possibleDraws = 8145060;
constexpr int neighborsPerGame = 1 + picks * (balls - picks);
using Mask = std::uint64_t;
using Neighborhood = std::array<int, neighborsPerGame>;
using Choose = std::array<std::array<int, balls + 1>, picks + 1>;

Choose makeChoose() {
    Choose result{};
    result[0].fill(1);
    for (int n = 1; n <= balls; ++n) {
        for (int k = 1; k <= picks; ++k) {
            result[k][n] = result[k][n - 1] + result[k - 1][n - 1];
        }
    }
    return result;
}

const Choose choose = makeChoose();

Mask readMask() {
    Mask mask;
    if (!(std::cin >> mask) || (mask >> balls) != 0 || __builtin_popcountll(mask) != picks) {
        throw std::runtime_error("expected a 45-bit game mask with six distinct balls");
    }
    return mask;
}

void neighborhood(Mask mask, Neighborhood& out) {
    std::array<int, picks> game;
    int center = 0;
    for (int i = 0; i < picks; ++i) {
        game[i] = __builtin_ctzll(mask);
        mask &= mask - 1;
        center += choose[i + 1][game[i]];
    }
    int used = 0;
    out[used++] = center;
    for (int removed = 0; removed < picks; ++removed) {
        std::array<int, picks> fiveWithSentinel;
        int offset = 0;
        int kept = 0;
        for (int i = 0; i < picks; ++i) {
            if (i != removed) {
                fiveWithSentinel[kept] = game[i];
                offset += choose[kept + 2][game[i]];
                ++kept;
            }
        }
        fiveWithSentinel[kept] = balls;
        // As insertion moves across one retained ball its index in the combinadic changes by one.
        int start = 0;
        for (int i = 0; i < picks; ++i) {
            int stop = fiveWithSentinel[i];
            for (int n = start; n < stop; ++n) {
                if (n != game[removed]) {
                    out[used++] = offset + choose[i + 1][n];
                }
            }
            if (stop != balls) {
                offset += choose[i + 1][stop] - choose[i + 2][stop];
            }
            start = stop + 1;
        }
    }
    if (used != neighborsPerGame) {
        throw std::runtime_error("wrong neighborhood size");
    }
}

void processRound(int round) {
    std::vector<Mask> pool(poolSize);
    std::unordered_set<Mask> members;
    members.reserve(poolSize * 2);
    std::vector<Neighborhood> originalNeighborhoods(poolSize);
    // An outcome is covered by at most 235 distinct games, so counts fit in a byte.
    std::vector<std::uint8_t> counts(possibleDraws);
    int before = 0;
    for (int slot = 0; slot < poolSize; ++slot) {
        pool[slot] = readMask();
        if (!members.insert(pool[slot]).second) {
            throw std::runtime_error("duplicate game in original pool");
        }
        Neighborhood& outcomes = originalNeighborhoods[slot];
        neighborhood(pool[slot], outcomes);
        for (int index : outcomes) {
            before += counts[index]++ == 0;
        }
    }
    int covered = before;
    int accepted = 0;
    int duplicates = 0;
    std::vector<bool> visited(poolSize, false);
    Neighborhood proposedOutcomes;
    for (int attempt = 0; attempt < poolSize; ++attempt) {
        int slot;
        if (!(std::cin >> slot) || slot < 0 || slot >= poolSize || visited[slot]) {
            throw std::runtime_error("slots must be a permutation of 0..11999");
        }
        visited[slot] = true;
        Mask proposal = readMask();
        if (members.count(proposal)) {
            ++duplicates;
            continue;
        }
        const Neighborhood& oldOutcomes = originalNeighborhoods[slot];
        int lost = 0;
        for (int index : oldOutcomes) {
            lost += --counts[index] == 0;
        }
        neighborhood(proposal, proposedOutcomes);
        int gained = 0;
        for (int index : proposedOutcomes) {
            gained += counts[index] == 0;
        }
        if (gained > lost) {
            for (int index : proposedOutcomes) {
                ++counts[index];
            }
            members.erase(pool[slot]);
            members.insert(proposal);
            pool[slot] = proposal;
            covered += gained - lost;
            ++accepted;
        } else {
            for (int index : oldOutcomes) {
                ++counts[index];
            }
        }
    }
    int exactCovered = 0;
    int multiplicity = 0;
    for (std::uint8_t count : counts) {
        exactCovered += count != 0;
        multiplicity += count;
    }
    if (exactCovered != covered || multiplicity != poolSize * neighborsPerGame || members.size() != poolSize) {
        throw std::runtime_error("final pool or outcome counts failed verification");
    }
    std::cout << round << ' ' << before << ' ' << covered << ' ' << accepted << ' ' << duplicates << '\n';
    for (int i = 0; i < poolSize; ++i) {
        if (i != 0) std::cout << ' ';
        std::cout << pool[i];
    }
    std::cout << '\n' << std::flush;
    if (!std::cout) throw std::runtime_error("failed writing swap result");
}
} // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int round = 0;
    try {
        while (std::cin >> round) {
            processRound(round);
        }
        if (!std::cin.eof()) throw std::runtime_error("invalid round header");
    } catch (const std::exception& error) {
        std::cerr << "round " << round << ": " << error.what() << '\n';
        return 1;
    }
    return 0;
}
