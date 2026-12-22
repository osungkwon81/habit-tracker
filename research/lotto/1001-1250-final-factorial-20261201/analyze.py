"""Aggregate matched three-seed 6/45 replays with the draw as the statistical unit."""
import math
from collections import Counter
from functools import lru_cache


CONTROLS = ("tournament", "random")
REPLICAS = 3


def _hit(grades, cutoff):
    return any(0 < g <= cutoff for g in grades)


def _upper_tail(count, draws, p):
    return math.fsum(math.comb(draws, i) * p**i * (1-p)**(draws-i)
                     for i in range(count, draws+1))


@lru_cache(maxsize=None)
def _lower_cp(count, draws):
    if not count:
        return 0.
    lo, hi = 0., 1.
    # Six input probabilities, two tails each, imply joint coverage >= 95%.
    tail = .05 / (2*2*REPLICAS)
    for _ in range(54):
        mid = (lo+hi)/2
        if _upper_tail(count, draws, mid) < tail:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def _probability_bounds(count, draws):
    return _lower_cp(count, draws), 1-_lower_cp(draws-count, draws)


def _paired(differences, comparisons):
    draws = len(differences)
    total = sum(differences)
    ways = {0: 1}
    for d in differences:
        if not d:
            continue
        size = abs(d)
        updated = Counter()
        for key, value in ways.items():
            updated[key+size] += value
            updated[key-size] += value
        ways = updated
    p = sum(value for key, value in ways.items() if abs(key) >= abs(total))/sum(ways.values())
    # E[D] = sum_{k=1..3} P(D>=k) - sum_{k=1..3} P(D<=-k).
    lower = upper = 0.
    for k in range(1, REPLICAS+1):
        pos = _probability_bounds(sum(d >= k for d in differences), draws)
        neg = _probability_bounds(sum(d <= -k for d in differences), draws)
        lower += pos[0]-neg[1]
        upper += pos[1]-neg[0]
    return {
        "rounds": draws, "gainedRounds": sum(d > 0 for d in differences),
        "lostRounds": sum(d < 0 for d in differences),
        "deltaPP": 100*total/(REPLICAS*draws),
        "conservative95PP": [max(-100.,100*lower/REPLICAS), min(100.,100*upper/REPLICAS)],
        "signFlipTwoSided": p, "bonferroni60": min(1., comparisons*p),
    }


def _raw(rows, source):
    counts = [[row["replicas"][k][source]["raw"] for row in rows] for k in range(REPLICAS)]
    if any(len(c) != 6 or sum(c) != 12000 for seed in counts for c in seed):
        raise ValueError(f"invalid raw outcomes for {source}")
    return {
        "fifth400to500": [sum(400 <= c[5] <= 500 for c in seed) for seed in counts],
        "fifth400plus": [sum(c[5] >= 400 for c in seed) for seed in counts],
        "below200": [sum(c[5] < 200 for c in seed) for seed in counts],
        "rawHighRounds": [sum(sum(c[1:4]) > 0 for c in seed) for seed in counts],
        "meanFifth": [sum(c[5] for c in seed)/len(seed) for seed in counts],
    }


def _cell(rows, source, method):
    counts = [[0]*5 for _ in range(REPLICAS)]
    early, late, early_fourth, fourth, any_prize = [[0]*REPLICAS for _ in range(5)]
    round_hits, unique, winners = [], [], []
    for i, row in enumerate(rows):
        hits = 0
        for seed, rep in enumerate(row["replicas"]):
            selection = rep[source]["choices"][method]
            grades, games = selection["grades"], selection["games"]
            if len(grades) != 10 or len(set(games)) != 10 or len(games) != 10:
                raise ValueError(f"incomplete portfolio for {row['draw']}/{seed}/{source}/{method}")
            for slot, (grade, game) in enumerate(zip(grades,games,strict=True),1):
                if grade == 0:
                    continue
                if not 1 <= grade <= 5:
                    raise ValueError(f"invalid grade in {row['draw']}")
                counts[seed][grade-1] += 1
                if grade <= 3:
                    winners.append({"draw":row["draw"], "seed":seed, "slot":slot, "grade":grade,
                                    "numbers":[b+1 for b in range(45) if game & (1<<b)]})
            high = _hit(grades,3)
            fourth_hit = _hit(grades,4)
            if i < len(rows)//2:
                early[seed] += high
                early_fourth[seed] += fourth_hit
            else:
                late[seed] += high
            fourth[seed] += fourth_hit
            any_prize[seed] += any(grades)
            hits += high
        if hits:
            unique.append(row["draw"])
        round_hits.append(hits)
    high = [a+b for a,b in zip(early,late,strict=True)]
    return ({"high":high, "uniqueHighDraws":unique, "seedsWithHigh":sum(n>0 for n in high),
             "counts":counts, "fourthRounds":fourth, "anyRounds":any_prize, "firstHigh":early,
             "lastHigh":late, "firstFourth":early_fourth,
             "lastFourth":[a-b for a,b in zip(fourth,early_fourth,strict=True)],
             "top":winners, "paired":{}}, round_hits)


def summarize(rows, sources, methods):
    if (len(rows) != 250 or [row["draw"] for row in rows] != list(range(1001,1251))
            or any(len(row["replicas"]) != REPLICAS for row in rows)
            or len(methods) != 5 or len(sources) != 6):
        raise ValueError("expected 250 ordered draws, 3 paired replicas and 30 cells")
    raw, cells = {}, {}
    leader = None
    leader_score = None
    for source in sources:
        raw[source] = _raw(rows,source)
        cells[source], hits_by_method = {}, {}
        for method in [*methods,*CONTROLS]:
            cell, hits_by_method[method] = _cell(rows,source,method)
            cells[source][method] = cell
        for method in methods:
            cell = cells[source][method]
            for control in CONTROLS:
                d = [a-b for a,b in zip(hits_by_method[method],hits_by_method[control],strict=True)]
                cell["paired"][control] = _paired(d,len(sources)*len(methods)*len(CONTROLS))
            score = (sum(cell["firstHigh"]),sum(h>0 for h in cell["firstHigh"]),sum(cell["firstFourth"]))
            if leader_score is None or score > leader_score:
                leader_score = score
                leader = {"source":source, "method":method, "firstHigh":cell["firstHigh"],
                          "firstFourth":cell["firstFourth"], "lastHigh":cell["lastHigh"],
                          "lastFourth":cell["lastFourth"],
                          "lastUniqueHighDraws":[d for d in cell["uniqueHighDraws"] if d >= 1126]}
    return {"raw":raw, "cells":cells, "earlyLeader":leader,
            "statistics":"Seed lists ordered 0,1,2. Primary hit is grade 1..3 in ten games. Paired signed differences of the number of seeds hitting on each draw. Exact sign-flip tests require sign exchangeability under the null. Conservative per-comparison 95% intervals in percentage points use six exact binomial tail probabilities and Bonferroni combination under independent draws. Raw upper-hit opportunities and repeated seeds are not additional independent draws."}
