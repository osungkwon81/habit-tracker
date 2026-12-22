#pragma once
#include "driver_case160000.cpp"

namespace hybrid {

struct Inputs {
    Pool pool759;
    Pool pool10;
    rounds::Ten installed;
    review::Points points;
};

Inputs source(const std::vector<third::Panel>& panels,const Pool& past,Mask seed) {
    const Pool recent(past.rend()-52,past.rend());
    namespace ref=finalsource::detail;
    const ref::Panel focus(panels[0].mask);
    ref::Rng random(seed^0x734aae29ULL^0x5e777fb9c330f1b7ULL);
    const Pool original=ref::unique_by_slot([&](int slot){return ref::ticket(focus,slot%2==0?2:5,random);});
    const Pool app=yesterday(panels[0].mask,seed^0x1d5ce8b77ULL,original);
    const Pool case52=fourth::rebuild52(app,panels,seed);
    const Pool case242=fifth::ref242(case52,app,seed);
    const Pool case51=third::case51(app,panels[6].mask,recent,seed).pool;
    std::array<Membership,4> earlier{};
    const std::array<const Pool*,4> early{&app,&case52,&case242,&case51};
    for (int i=0;i<4;++i) for (Mask m:*early[i]) earlier[i].add(m);
    fifth::Pairs pairs{};
    for (Mask m:recent) fifth::each_pair(m,[&](int i){++pairs[i];});
    const Pool case248=merged::rebuild248(case242,case52,case51,panels[1],earlier,pairs,seed);
    const std::array<const Pool*,6> reserves{&app,&case52,&case242,&case51,&case248,&original};
    const Pool case405=prequential::rebuild_merge(case248,case52,reserves,panels[1],panels[0],seed,2,80,90,5,2);
    const Pool case749=prequential::rebuild_merge(case242,app,reserves,panels[1],panels[0],seed,3,98,50,45,4);
    const std::array<const Pool*,6> verification{&app,&case242,&case248,&case405,&case749,&case52};
    std::array<Membership,6> refs{};
    for (int i=0;i<6;++i) for (Mask m:*verification[i]) refs[i].add(m);
    const prequential::HistoryIndex history(past);
    const std::array<const Pool*,7> previous{&case405,&case749,&app,&case242,&case248,&case51,&original};
    const auto previous_banks=prequential::raw_banks(past,previous,seed^0x89623c87ULL);
    const Pool shared=prequential::donor_orders(prequential::evidence(previous_banks[4],history,refs),
        seed^(5*0x239e17b31ULL))[1];
    const Pool case230=final20::rebuild_case(case405,history,refs,shared,seed^0x5d1e35dbULL,4);
    const Pool case880=final20::rebuild_case(app,history,refs,shared,seed^(4*0x5d1e35dbULL),2);
    const final20::Roots previous_run_roots{&case405,&case230,&case880,&app};
    const std::array<const Pool*,8> donor_refs{&case405,&case230,&case880,&app,&case242,&case248,&case51,&original};
    const auto banks=final20::make_banks(previous_run_roots,recent,donor_refs,panels[1],panels[0],seed^0x23af0936ULL);
    const Mask score_seed=seed^0x9971cdd221ULL;
    const auto root230=final20::score(case230,history,refs,panels[1].mask,score_seed);
    const auto root880=final20::score(case880,history,refs,panels[1].mask,score_seed);
    const auto bank4=final20::score(banks[4],history,refs,panels[1].mask,score_seed);
    const auto bank1=final20::score(banks[1],history,refs,panels[1].mask,score_seed);
    auto case759=compressed::reproduce(root230,bank4,2,10800,2);
    const auto case988=compressed::reproduce(root230,bank1,4,11880,3);
    const auto case1218=compressed::reproduce(root880,bank4,2,7800,1);
    const std::array<const Pool*,10> roots{&case759.raw,&case405,&case230,&case988.raw,&case1218.raw,
                                           &app,&case749,&case248,&case242,&case880};
    std::vector<Membership> consensus(roots.size());
    for (std::size_t i=0;i<roots.size();++i) for (auto m:*roots[i]) consensus[i].add(m);

    const Pool no_donors;
    auto points=review::evidence(roots,consensus,history,no_donors,no_donors);
    Pool raw=focus10::reproduce(roots,points,panels[1].mask,seed);
    const Mask root_seed=seed^0x91ac1de2ULL;
    const compressed::PoolOrdering previous_759(case759.raw,history,consensus,recent,root_seed);
    const auto groups759=broad::shapes(previous_759.ranked[2],panels[1].mask,consensus);
    const Mask salt=root_seed^(3*0xe0573c9ULL)^0xaff76b33ULL^(5*0xbc981a55ULL);
    const Pool first=broad::initial(previous_759,groups759,2,0,4,salt);
    const Pool mid=broad::middle(first,4,4,salt^(5*0x41e79c33ULL));
    const auto installed=broad::select(mid,broad::overlaps(mid),8,4,salt);
    return {std::move(case759.raw),std::move(raw),installed,std::move(points)};
}

}  // namespace hybrid
