#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace rs {
namespace detail {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
constexpr int size = 12000;
constexpr int probes = 12;
constexpr Mask all = (Mask{1} << 45) - 1;

inline Mask mix(Mask x) {
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

struct Random {
    Mask state;
    unsigned index(unsigned n) {
        const Mask cutoff = (Mask{0} - n) % n;
        for (;;) {
            state += 0x9e3779b97f4a7c15ULL;
            auto product = static_cast<__uint128_t>(mix(state)) * n;
            if (static_cast<Mask>(product) >= cutoff)
                return static_cast<unsigned>(product >> 64);
        }
    }
};

class Membership {
    static constexpr unsigned capacity = 32768;
    std::vector<Mask> slots;
public:
    explicit Membership(const Pool& kept) : slots(capacity) {
        for (Mask m : kept) {
            if ((m & ~all) || __builtin_popcountll(m) != 6 || !insert(m))
                throw std::invalid_argument("invalid protected ticket");
        }
    }
    bool insert(Mask m) {
        unsigned i = static_cast<unsigned>(mix(m)) & (capacity - 1);
        while (slots[i]) {
            if (slots[i] == m) return false;
            i = (i + 1) & (capacity - 1);
        }
        slots[i] = m;
        return true;
    }
};

struct Shell {
    Mask centre;
    std::array<Mask,20> triples{};
    std::array<Mask,39> outside{};
    explicit Shell(Mask m) : centre(m) {
        std::array<Mask,6> inside{};
        int ni = 0, no = 0;
        for (int b = 0; b < 45; ++b) {
            const Mask bit = Mask{1} << b;
            if (m & bit) inside[ni++] = bit;
            else outside[no++] = bit;
        }
        int t = 0;
        for (int i = 0; i < 4; ++i) for (int j = i+1; j < 5; ++j)
            for (int k = j+1; k < 6; ++k) triples[t++] = inside[i] | inside[j] | inside[k];
    }
    Mask draw(Random& rng) const {
        Mask other = 0;
        for (int selected = 0; selected < 3;) {
            auto bit = outside[rng.index(39)];
            if (!(other & bit)) { other |= bit; ++selected; }
        }
        return other | triples[rng.index(20)];
    }
};

inline Mask fair(Random& rng) {
    Mask m = 0;
    for (int selected = 0; selected < 6;) {
        auto bit = Mask{1} << rng.index(45);
        if (!(m & bit)) { m |= bit; ++selected; }
    }
    return m;
}

inline int needed(const Pool& parent, const Pool& kept) {
    if (parent.size() != size || kept.size() < probes || kept.size() >= size)
        throw std::invalid_argument("expected 12000 parent games and a protected subset");
    return size - static_cast<int>(kept.size());
}

inline std::vector<Shell> anchors(const Pool& kept, int n, Random& rng) {
    std::vector<int> ids(kept.size());
    std::iota(ids.begin(), ids.end(), 0);
    std::vector<Shell> result;
    for (int k = 0; k < n; ++k) {
        std::swap(ids[k], ids[k + rng.index(static_cast<unsigned>(kept.size()-k))]);
        result.emplace_back(kept[ids[k]]);
    }
    return result;
}

inline int choose(int n, int k) {
    if (k < 0 || k > n) return 0;
    int value = 1;
    for (int j = 1; j <= k; ++j) value = value * (n-j+1) / j;
    return value;
}

inline std::array<double,7> shell_chance() {
    std::array<double,7> result{};
    const int shell_size = choose(6,3)*choose(39,3);
    for (int shared = 0; shared <= 6; ++shared) {
        int count = 0;
        for (int x = 0; x <= 3; ++x) {
            count += choose(shared,x)*choose(6-shared,3-x)
                   * choose(6-shared,3-x)*choose(33+shared,x);
        }
        result[shared] = static_cast<double>(count)/shell_size;
    }
    return result;
}
} // namespace detail

inline std::vector<std::uint64_t> shells(const std::vector<std::uint64_t>& parent,
                                          const std::vector<std::uint64_t>& kept, std::uint64_t seed) {
    using namespace detail;
    const int count = needed(parent,kept);
    Membership seen(kept);
    Random rng{seed ^ 0x9ac34739b2d65481ULL};
    auto centres = anchors(kept,std::max(1,(count+90)/180),rng);
    Pool donors;
    donors.reserve(count);
    while (static_cast<int>(donors.size()) < count) {
        Mask m = centres[donors.size()%centres.size()].draw(rng);
        if (seen.insert(m)) donors.push_back(m);
    }
    return donors;
}

inline std::vector<std::uint64_t> calibrated(const std::vector<std::uint64_t>& parent,
                                              const std::vector<std::uint64_t>& kept, std::uint64_t seed) {
    using namespace detail;
    constexpr int block_size = 128;
    const int count = needed(parent,kept);
    Membership seen(kept);
    Random rng{seed ^ 0xdf8369d20ca47465ULL};
    auto centres = anchors(kept,probes,rng);
    std::array<int,probes> counts{};
    for (int i = 0; i < probes; ++i) {
        for (Mask m : kept) counts[i] += __builtin_popcountll(m & centres[i].centre) == 3;
    }
    static const auto chance = shell_chance();
    constexpr double p_fair = (20.*9139.)/8145060.;
    std::array<std::array<double,probes>,probes+1> proposal{};
    proposal[0].fill(p_fair);
    for (int j = 0; j < probes; ++j) {
        for (int i = 0; i < probes; ++i)
            proposal[j+1][i] = chance[__builtin_popcountll(centres[j].centre & centres[i].centre)];
    }
    Pool donors;
    donors.reserve(count);
    while (static_cast<int>(donors.size()) < count) {
        const int remaining = count - static_cast<int>(donors.size());
        const int block = std::min(remaining,block_size);
        std::array<double,3> best_score{};
        int best_mode = -1;
        for (int mode = 0; mode <= probes; ++mode) {
            std::array<double,3> score{};
            for (int i = 0; i < probes; ++i) {
                double projected = counts[i] + block*proposal[mode][i] + (remaining-block)*p_fair;
                double distance = std::max({0.,415.-projected,projected-485.});
                score[0] += distance == 0.;
                score[1] -= std::min(200.,distance);
                score[2] -= std::abs(projected-450.);
            }
            if (best_mode < 0 || score > best_score) { best_mode = mode; best_score = score; }
        }
        const auto prior_size = donors.size();
        for (int n = 0; n < block;) {
            Mask ticket = best_mode ? centres[best_mode-1].draw(rng) : fair(rng);
            if (seen.insert(ticket)) { donors.push_back(ticket); ++n; }
        }
        for (int i = 0; i < probes; ++i) {
            for (std::size_t j = prior_size; j < donors.size(); ++j)
                counts[i] += __builtin_popcountll(donors[j] & centres[i].centre) == 3;
        }
    }
    return donors;
}
} // namespace rs
