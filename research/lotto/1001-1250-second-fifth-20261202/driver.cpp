#include <CommonCrypto/CommonDigest.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
#include "sources.hpp"
#include "bands.hpp"

using rb::Mask;
using rb::Pool;
constexpr int size = 12000;
constexpr std::array<int, 4> kept_sizes{3000, 6000, 9000, 10800};

class Membership {
    std::vector<Mask> slots = std::vector<Mask>(32768);
    std::size_t index(Mask m) const {
        Mask h = (m ^ (m >> 30)) * 0xbf58476d1ce4e5b9ULL;
        h = (h ^ (h >> 27)) * 0x94d049bb133111ebULL;
        auto i = (h ^ (h >> 31)) & 32767;
        while (slots[i] && slots[i] != m) i = (i + 1) & 32767;
        return i;
    }
public:
    bool add(Mask m) {
        auto& slot = slots[index(m)];
        if (slot) return false;
        slot = m;
        return true;
    }
    bool contains(Mask m) const { return slots[index(m)] != 0; }
};

int count(Mask m) { return __builtin_popcountll(m); }

std::string hash(const Pool& pool) {
    std::array<unsigned char, CC_SHA256_DIGEST_LENGTH> digest{};
    CC_SHA256(pool.data(), static_cast<CC_LONG>(pool.size() * sizeof(Mask)), digest.data());
    std::string result;
    for (auto b : digest) {
        result += "0123456789abcdef"[b >> 4];
        result += "0123456789abcdef"[b & 15];
    }
    return result;
}

Mask read_mask() {
    Mask m;
    if (!(std::cin >> m) || m >> 45 || count(m) != 6)
        throw std::runtime_error("invalid historical draw");
    return m;
}

std::array<int, 6> grade(const Pool& pool, Mask main, Mask bonus) {
    std::array<int, 6> grades{};
    for (Mask m : pool) {
        const int n = count(m & main);
        ++grades[n == 6 ? 1 : n == 5 ? (m & bonus ? 2 : 3) : n == 4 ? 4 : n == 3 ? 5 : 0];
    }
    return grades;
}

void emit(const std::array<int, 6>& grades) {
    for (int v : grades) std::cout << v << ' ';
    std::cout << '\n';
}

Pool yesterday(Mask focus, Mask seed, const Pool& original) {
    Pool shuffled = original;
    std::mt19937_64 random(seed ^ 0xd0517ULL);
    std::shuffle(shuffled.begin(), shuffled.end(), random);
    Pool kept(shuffled.begin(), shuffled.begin() + 4800);
    auto design = rb::fit(original, kept, focus, false);
    rb::Sampler sampler(focus, design, seed ^ 0x317acULL);
    Membership seen;
    for (Mask m : kept) seen.add(m);
    for (int attempts = 0; kept.size() < size; ++attempts) {
        if (attempts == 3000000) throw std::runtime_error("baseline stratum exhausted");
        Mask m = sampler.next(kept.size() - 4800);
        if (seen.add(m)) kept.push_back(m);
    }
    return kept;
}

using Mix = std::array<int, 7>;
struct Fit { Mix units{}; std::array<double, 3> score{-1.e100, -1.e100, -1.e100}; };

double ramp(double x, double lo, double hi) {
    return std::clamp((x - lo) / (hi - lo), 0., 1.);
}

std::array<Fit, 5> mixes(const Mix& kept, const Mix& reference, const Mix& recent, int kept_size) {
    const auto& model = rb::detail::model();
    const int unit = (size - kept_size) / 20;
    const double total = 8145060.;
    std::array<double, 7> base{};
    for (int h = 0; h <= 6; ++h) for (int k = 0; k <= 6; ++k)
        base[k] += kept[h] * model.probability[h][k];
    std::array<Fit, 5> results;
    auto offer = [&](const Mix& mix, int recipe) {
        for (int h = 0; h <= 6; ++h)
            if (mix[h] * unit > model.capacity[h] - kept[h]) return;
        double band = 0, soft_band = 0, above = 0, low = 0, deviation = 0, conditional = 0, empirical = 0;
        for (int k = 0; k <= 6; ++k) {
            double fifth = base[k];
            for (int h = 0; h <= 6; ++h) fifth += mix[h] * unit * model.probability[h][k];
            const double p = model.capacity[k] / total;
            const double hit = ramp(fifth, 380, 420) * (1 - ramp(fifth, 480, 520));
            if (fifth >= 415 && fifth <= 485) {
                band += p;
                deviation += p * std::abs(fifth - 450);
            }
            soft_band += p * hit;
            above += p * ramp(fifth, 380, 420);
            low += p * (1 - ramp(fifth, 180, 220));
            conditional += (0.55 * p + 0.45 * reference[k] / size) * hit;
            empirical += (0.8 * p + 0.2 * recent[k] / 52.) * hit;
        }
        const std::array<std::array<double, 3>, 5> scores{{
            {band, -low, -deviation}, {soft_band, -low, above},
            {above - 0.12 * low, soft_band, -low},
            {soft_band - 0.45 * low, above, -low},
            {conditional + 0.2 * empirical, above, -low}}};
        if (scores[recipe] > results[recipe].score) results[recipe] = {mix, scores[recipe]};
    };
    for (int a = 0; a <= 6; ++a) for (int b = a + 1; b <= 6; ++b) {
        for (int x = 0; x <= 20; ++x) {
            Mix m{}; m[a] = x; m[b] = 20 - x;
            offer(m, 0);
        }
        for (int c = b + 1; c <= 6; ++c)
            for (int x = 1; x <= 18; ++x) for (int y = 1; y <= 19 - x; ++y) {
                Mix m{}; m[a] = x; m[b] = y; m[c] = 20 - x - y;
                const int least = std::min({m[a], m[b], m[c]});
                // Four disjoint mix families avoid comparing identical cases under different labels.
                offer(m, std::clamp(least - 1, 1, 4));
            }
    }
    for (const auto& f : results)
        if (f.score[0] < -1.e90) throw std::runtime_error("no feasible donor mix");
    return results;
}

struct Case {
    Pool pool;
    Mix mix;
    int kept;
    int overlap;
};

Case generate(const Pool& retained, const Membership& protected_tickets,
              const Membership& prior, Mask focus, Mask seed, Mix mix) {
    Case result{retained, mix, static_cast<int>(retained.size()), static_cast<int>(retained.size())};
    result.pool.reserve(size);
    auto seen = protected_tickets;
    std::array<int, 20> schedule{};
    int index = 0;
    for (int h = 0; h <= 6; ++h) for (int j = 0; j < mix[h]; ++j) schedule[index++] = h;
    if (index != 20) throw std::runtime_error("invalid donor proportions");
    // The existing sampler can draw uniformly in a single stratum using a degenerate mixture.
    std::vector<rb::Sampler> generators;
    generators.reserve(7);
    for (int h = 0; h <= 6; ++h) {
        rb::Design d = h == 0 ? rb::Design{0, 1, 20} : rb::Design{0, h, 0};
        generators.emplace_back(focus, d, seed ^ ((h + 1) * 0x9e3779b97f4a7c15ULL));
    }
    for (int attempts = 0; result.pool.size() < size; ++attempts) {
        if (attempts == 3000000) throw std::runtime_error("candidate stratum exhausted");
        const Mask m = generators[schedule[(result.pool.size() - result.kept) % 20]].next(0);
        if (!seen.add(m)) continue;
        result.pool.push_back(m);
        result.overlap += prior.contains(m);
    }
    return result;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw, replica;
    Mask seed;
    while (std::cin >> draw >> replica >> seed) {
        std::array<Mask, 5> focuses{};
        for (auto& focus : focuses)
            if (!(std::cin >> focus) || focus >> 45 || count(focus) != 15) return 2;
        Pool recent(52);
        for (auto& m : recent) m = read_mask();
        using namespace finalsource::detail;
        const Panel panel(focuses[0]);
        Rng random(seed ^ 0x734aae29ULL ^ 0x5e777fb9c330f1b7ULL);
        auto original = unique_by_slot([&](int slot) { return ticket(panel, slot % 2 == 0 ? 2 : 5, random); });
        Pool prior = yesterday(focuses[0], seed ^ 0x1d5ce8b77ULL, original);
        Pool shuffled = prior;
        std::mt19937_64 perm(seed ^ 0x93f82a16b1ULL);
        std::shuffle(shuffled.begin(), shuffled.end(), perm);
        Membership prior_members;
        for (Mask m : prior) prior_members.add(m);
        std::vector<Case> cases;
        cases.reserve(100);
        for (int label = 0; label < 5; ++label) {
            const Mask focus = focuses[label];
            Mix prior_counts{}, recent_counts{};
            for (Mask m : prior) ++prior_counts[count(m & focus)];
            for (Mask m : recent) ++recent_counts[count(m & focus)];
            for (int keep : kept_sizes) {
                Pool retained(shuffled.begin(), shuffled.begin() + keep);
                Membership retained_members;
                Mix kept{};
                for (Mask m : retained) { retained_members.add(m); ++kept[count(m & focus)]; }
                for (const auto& f : mixes(kept, prior_counts, recent_counts, keep)) {
                    cases.push_back(generate(retained, retained_members, prior_members, focus,
                        seed ^ (focus * 0x2409b173ULL), f.units));
                }
            }
        }
        std::cout << "READY " << draw << ' ' << replica << '\n';
        std::cout << hash(original) << '\n' << hash(prior) << '\n';
        for (const auto& c : cases) {
            std::cout << hash(c.pool) << ' ' << c.overlap;
            for (int n : c.mix) std::cout << ' ' << n;
            std::cout << '\n';
        }
        std::cout.flush();
        int verified;
        if (!(std::cin >> verified) || verified != draw) return 2;
        Mask main = read_mask(), bonus;
        if (!(std::cin >> bonus) || bonus >> 45 || count(bonus) != 1 || (bonus & main)) return 2;
        emit(grade(original, main, bonus));
        emit(grade(prior, main, bonus));
        for (int i = 0; i < 100; ++i) {
            emit(grade(cases[i].pool, main, bonus));
            if ((37*i + 17 + replica*23) % 250 == draw - 1001) {
                for (Mask m : cases[i].pool) std::cout << m << ' ';
                std::cout << '\n';
            }
        }
        std::cout.flush();
    }
    return std::cin.eof() ? 0 : 1;
}
