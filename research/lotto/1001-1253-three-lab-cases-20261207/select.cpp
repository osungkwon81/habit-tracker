// Reuse the exact two-/three-game intersection tables and ten-game coverage calculation.
#define main previousSwapMain
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
#include <numeric>
#include <string>
#include <unordered_set>

using Games = std::vector<Mask>;

Mask readMask(std::istream& input) {
    unsigned char bytes[8];
    if (!input.read(reinterpret_cast<char*>(bytes), 8)) throw std::runtime_error("Incomplete raw pool");
    Mask value = 0;
    for (auto b : bytes) value = (value << 8) | b;
    assert(bits(value) == 6 && value <= full);
    return value;
}

int exactGain(Mask game, const Games& prefix) {
    // Enumerate only draws winning both the candidate and at least one prefix game.
    Games overlap;
    for (auto old : prefix) {
        int common = bits(game & old);
        Mask cells[] = {game & old, game & ~old, old & ~game, full & ~(old | game)};
        Games choices[4][7];
        for (auto pattern : pairPatterns[common]) {
            for (int i=0; i<4; ++i) if (choices[i][pattern[i]].empty())
                subsets(cells[i], pattern[i], 0, choices[i][pattern[i]]);
            for (auto a : choices[0][pattern[0]]) for (auto b : choices[1][pattern[1]])
                for (auto c : choices[2][pattern[2]]) for (auto d : choices[3][pattern[3]])
                    overlap.push_back(a | b | c | d);
        }
    }
    std::sort(overlap.begin(), overlap.end());
    return one - int(std::unique(overlap.begin(), overlap.end()) - overlap.begin());
}

std::pair<Mask,int> bestAddition(const Games& raw, const Games& prefix) {
    struct Candidate {int index, lower, upper;};
    std::vector<Candidate> candidates;
    int bestGuaranteed = -1;
    for (int idx=0; idx<int(raw.size()); ++idx) {
        auto game = raw[idx];
        Ten shares{};
        int losses = 0, duplicateCorrection = 0;
        bool used = false;
        for (int i=0; i<int(prefix.size()); ++i) {
            shares[i] = bits(game & prefix[i]);
            if (shares[i] == 6) { used = true; break; }
            losses += pairs[shares[i]];
            for (int j=0; j<i; ++j) {
                auto intersection = prefix[i] & prefix[j];
                duplicateCorrection += triples[shares[i]][shares[j]][bits(intersection)][bits(game & intersection)];
            }
        }
        if (used) continue;
        int lower = one - losses, upper = lower + duplicateCorrection;
        bestGuaranteed = std::max(bestGuaranteed, lower);
        candidates.push_back({idx,lower,upper});
    }
    int best = -1;
    Mask selected = 0;
    for (auto c : candidates) {
        if (c.upper < bestGuaranteed || c.upper <= best) continue;
        int gain = c.lower == c.upper ? c.lower : exactGain(raw[c.index], prefix);
        assert(gain >= c.lower && gain <= c.upper);
        if (gain > best) { best = gain; selected = raw[c.index]; }
    }
    assert(selected && best >= bestGuaranteed);
    return {selected,best};
}

Mask mix(Mask x) {
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
int numberSum(Mask m) {
    int total=0;
    for (; m; m &= m-1) total += 1 + __builtin_ctzll(m);
    return total;
}
struct MatchCandidate { Mask mask; int sum, odds; };

Set matchRejected(const Games& raw, const Set& original, Mask tieSeed) {
    std::vector<MatchCandidate> choices;
    constexpr Mask oddMask = 0x155555555555ULL;
    for (auto m : raw) if (std::find(original.begin(),original.end(),m) == original.end())
        choices.push_back({m,numberSum(m),bits(m & oddMask)});
    std::sort(choices.begin(),choices.end(),[=](auto a, auto b) {return mix(a.mask ^ tieSeed) < mix(b.mask ^ tieSeed);});
    Set replica{};
    for (int pass=0; pass<=4; ++pass) {
        bool changed=false;
        for (int i=0; i<10; ++i) {
            int sum=numberSum(original[i]), odds=bits(original[i] & oddMask);
            Ten desired{};
            for (int j=0; j<10; ++j) desired[j]=bits(original[i] & original[j]);
            auto cost = [&](const MatchCandidate& x) {
                int loss = std::abs(sum-x.sum) + 20*std::abs(odds-x.odds);
                for (int j=0; j<10; ++j) if (j!=i && replica[j]) {
                    if (x.mask==replica[j]) return 1000000;
                    loss += 12*std::abs(desired[j]-bits(x.mask & replica[j]));
                }
                return loss;
            };
            Mask proposed = replica[i];
            int best = proposed ? cost({proposed,numberSum(proposed),bits(proposed & oddMask)}) : 1000000;
            for (const auto& candidate : choices) {
                if (!best) break;
                int score=cost(candidate);
                if (score<best) {best=score; proposed=candidate.mask;}
            }
            changed |= (proposed!=replica[i]);
            replica[i]=proposed;
        }
        if (!changed) break;
    }
    assert(std::unordered_set<Mask>(replica.begin(),replica.end()).size()==10);
    return replica;
}

int main(int argc,char** argv) {
    if (argc!=4) return 2;
    tables();
    const std::string folder=argv[1];
    std::ifstream fixed(folder+"/fixed.txt");
    int panel,round,expected=0;
    Set balanced,uniform;
    while (fixed>>panel>>round) {
        for (auto& m:balanced) fixed>>m;
        for (auto& m:uniform) fixed>>m;
        if (panel!=std::stoi(argv[2])) continue;
        std::ifstream poolFile(folder+"/"+std::to_string(panel)+"-"+std::to_string(round)+".bin",std::ios::binary);
        Set lab;
        Games raw(12000);
        for (auto& m:lab) m=readMask(poolFile);
        for (auto& m:raw) m=readMask(poolFile);
        Games prefix;
        int expectedCover=0;
        for (int i=0;i<5;++i) {
            expectedCover += exactGain(balanced[i],prefix);
            prefix.push_back(balanced[i]);
        }
        const int firstFiveCover=expectedCover;
        for (int k=0;k<5;++k) {
            auto [m,gain]=bestAddition(raw,prefix);
            expectedCover+=gain;
            prefix.push_back(m);
        }
        Set joint,naive;
        std::copy(prefix.begin(),prefix.end(),joint.begin());
        std::copy_n(balanced.begin(),5,naive.begin());
        int count=5;
        for (auto m:lab) if (count<10 && std::find(naive.begin(),naive.begin()+count,m)==naive.begin()+count)
            naive[count++]=m;
        assert(count==10);
        Mask tieSeed=(0x145B2ULL+round*1000003ULL) ^ (panel?0x37e4ac51ULL:0ULL) ^ 0x4d41544348ULL;
        auto rejected=matchRejected(raw,lab,tieSeed);
        std::array<Set,6> arms={balanced,uniform,lab,naive,joint,rejected};
        std::cout<<panel<<' '<<round<<' '<<firstFiveCover;
        for (auto& arm:arms) {
            int covered=Layout(arm).covered;
            if (&arm==&arms[4]) assert(covered==expectedCover);
            if (round==1001 && panel==0) assert(covered==exhaustive(arm));
            std::cout<<' '<<covered;
            for (auto m:arm) std::cout<<' '<<m;
        }
        std::cout<<'\n';
        ++expected;
    }
    return expected==std::stoi(argv[3]) ? 0 : 2;
}
