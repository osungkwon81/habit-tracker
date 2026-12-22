#include "inputs.hpp"
#include <queue>
#include <tuple>

namespace hybrid {
using rounds::Ten;
constexpr int pool_size=12000,retained_count=10800,donor_count=pool_size-retained_count;
constexpr int triple_slots=45*45*45;
constexpr int prefix_count=7;

struct Replacement {
    Pool pool, removed, added;
};

Replacement augment(const Pool& raw10,const Pool& raw759,Mask seed) {
    const Mask keep_seed=seed^0x8f96b4d7e320ULL;
    const Mask add_seed=seed^0x20e9ac567b1dULL;
    Pool order=raw10;
    std::sort(order.begin(),order.end(),[&](Mask a,Mask b) {
        return std::pair{fifth::mix(a^keep_seed),a}<std::pair{fifth::mix(b^keep_seed),b};
    });
    Membership raw10_members, retained;
    for (Mask m:raw10) raw10_members.add(m);
    for (int i=0;i<retained_count;++i) retained.add(order[i]);

    Replacement result;
    result.pool.reserve(pool_size);
    result.removed.reserve(donor_count);
    result.added.reserve(donor_count);
    std::vector<int> counts(triple_slots);
    const auto register_game=[&](Mask m) {
        third::triples(m,[&](int i) {++counts[i];});
    };
    for (Mask m:raw10) {
        if (retained.contains(m)) {
            result.pool.push_back(m);
            register_game(m);
        } else result.removed.push_back(m);
    }
    const auto score=[&](Mask m) {
        int points=0;
        third::triples(m,[&](int i) {points+=10000/(counts[i]+1);});
        return points;
    };
    using Candidate=std::tuple<int,Mask,Mask>;
    std::priority_queue<Candidate> candidates;
    for (Mask m:raw759) if (!raw10_members.contains(m))
        candidates.emplace(score(m),fifth::mix(m^add_seed),m);
    if (int(candidates.size())<donor_count || int(result.pool.size())!=retained_count)
        throw std::runtime_error("not enough eligible donors");

    while (int(result.added.size())<donor_count) {
        const auto [estimate,tie,m]=candidates.top();
        candidates.pop();
        const int current=score(m);
        // Scores only fall as additional games cover their triples.
        if (current<estimate) {
            candidates.emplace(current,tie,m);
        } else {
            result.pool.push_back(m);
            result.added.push_back(m);
            register_game(m);
        }
    }
    return result;
}

struct CompressedTen {
    Pool middle;
    Ten games;
};

CompressedTen case95998(const Pool& raw,const review::Points& points,Mask seed) {
    const auto ranked=focus10::orders(raw,points,seed^0x5911d7bb3ULL);
    const Mask first_seed=seed^(3*0xdbf662aULL)^(10*0x1d2ba63ULL)^(10*0x6216dbf3ULL);
    const Mask middle_seed=first_seed^(8*0x41037baULL);
    const Mask final_seed=middle_seed^(38*0x74fb9263ULL);
    const auto first=refine::first(ranked,{},2,9,9,first_seed);
    auto middle=refine::middle(first,review::counts(first),9,7,middle_seed);
    const auto games=refine::greedy(middle,refine::Exposure(middle,true),{},37,final_seed);
    return {std::move(middle),games};
}

class Subsets {
    std::array<std::unordered_set<Mask>,2> covered;
public:
    static std::array<int,2> missing_count(Mask ticket,const std::array<std::unordered_set<Mask>,2>& seen) {
        std::array<int,2> new_subsets{};
        for (Mask a=ticket;a;a&=a-1) {
            const Mask five=ticket^(a&-a);
            new_subsets[1]+=!seen[1].count(five);
            for (Mask b=a&(a-1);b;b&=b-1)
                new_subsets[0]+=!seen[0].count(five^(b&-b));
        }
        return new_subsets;
    }
    void add(Mask ticket) {
        for (Mask a=ticket;a;a&=a-1) {
            const Mask five=ticket^(a&-a);
            covered[1].insert(five);
            for (Mask b=a&(a-1);b;b&=b-1) covered[0].insert(five^(b&-b));
        }
    }
    int new_subsets(Mask ticket) const {
        const auto counts=missing_count(ticket,covered);
        return counts[0]+counts[1];
    }
};

Ten seven_plus_three(const CompressedTen& compressed,const Pool& raw,Mask seed) {
    Ten result{};
    Membership selected;
    Subsets covered;
    for (int i=0;i<prefix_count;++i) {
        result[i]=compressed.games[i];
        selected.add(result[i]);
        covered.add(result[i]);
    }
    for (int i=prefix_count;i<int(result.size());++i) {
        std::tuple<int,Mask,Mask> best{-1,0,0};
        for (Mask m:raw) if (!selected.contains(m)) {
            const auto candidate=std::tuple{covered.new_subsets(m),fifth::mix(seed^m),m};
            if (candidate>best) best=candidate;
        }
        result[i]=std::get<2>(best);
        selected.add(result[i]);
        covered.add(result[i]);
    }
    return result;
}

void validate(const Pool& raw,const Ten& games) {
    Membership available, selected;
    for (Mask m:raw) if (count(m)!=6 || m>>45 || !available.add(m))
        throw std::runtime_error("raw pool must contain distinct valid games");
    if (int(raw.size())!=pool_size) throw std::runtime_error("wrong raw pool size");
    for (Mask m:games) if (!available.contains(m) || !selected.add(m))
        throw std::runtime_error("invalid final game or game outside raw pool");
}

int outside(const Ten& games,const Pool& middle) {
    return std::count_if(games.begin()+prefix_count,games.end(),[&](Mask m) {
        return std::find(middle.begin(),middle.end(),m)==middle.end();
    });
}

template<typename Range>
void print(const Range& r) {
    for (auto x:r) std::cout<<x<<' ';
    std::cout<<'\n';
}
}  // namespace hybrid

int main() {
    using namespace hybrid;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw, rep;
    Mask seed;
    while (std::cin>>draw>>rep>>seed) {
        std::vector<third::Panel> panels;
        for (int width:{15,12,18,21,24,15,15}) {
            Mask m;
            if (!(std::cin>>m) || m>>45 || count(m)!=width) return 2;
            panels.emplace_back(m);
        }
        Pool past(312);
        for (Mask& m:past) m=read_mask();
        const auto input=source(panels,past,seed);
        const auto augmented=augment(input.pool10,input.pool759,seed);
        const auto standard=case95998(input.pool10,input.points,seed);
        const auto changed=case95998(augmented.pool,input.points,seed);
        const Mask rescue_seed=seed^0xf6a423b7910dULL;
        const std::array<Ten,5> results{input.installed,standard.games,changed.games,
            seven_plus_three(standard,input.pool10,rescue_seed),
            seven_plus_three(changed,augmented.pool,rescue_seed)};
        const std::array<const Pool*,5> sources{&input.pool759,&input.pool10,&augmented.pool,&input.pool10,&augmented.pool};
        Pool all_finals;
        for (std::size_t i=0;i<results.size();++i) {
            validate(*sources[i],results[i]);
            all_finals.insert(all_finals.end(),results[i].begin(),results[i].end());
        }
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        std::cout<<hash(input.pool759)<<' '<<hash(input.pool10)<<' '<<hash(augmented.pool)<<' '<<hash(all_finals)<<'\n';
        print(std::array{outside(results[3],standard.middle),outside(results[4],changed.middle)});
        for (const auto& games:results) print(games);
        std::cout<<std::flush;

        int confirmation;
        if (!(std::cin>>confirmation) || confirmation!=draw) return 2;
        const Mask main=read_mask();
        Mask bonus;
        if (!(std::cin>>bonus) || count(bonus)!=1 || bonus>>45 || (main&bonus)) return 2;
        for (const auto* pool:{&input.pool759,&input.pool10,&augmented.pool}) review::byte_counts(*pool,main,bonus);
        std::cout<<'\n';
        for (const auto& ten:results) std::cout<<compressed::packed_grade(ten,main,bonus)<<' ';
        std::cout<<'\n';
        print(augmented.removed);
        print(augmented.added);
        std::cout<<std::flush;
    }
    return std::cin.eof()?0:1;
}
