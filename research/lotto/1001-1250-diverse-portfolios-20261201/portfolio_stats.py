import math
from collections import Counter
from itertools import combinations


def structure(games, old_union):
    if len(set(games)) != 10 or len(games) != 10:
        raise ValueError("a portfolio needs ten distinct tickets")
    covered = 0
    for game in games:
        if game.bit_count() != 6 or game <= 0 or game.bit_length() > 45:
            raise ValueError("invalid 6/45 ticket")
        covered |= game
    return {"balls": covered.bit_count(),
            "shared": sum((a & b).bit_count() for a,b in combinations(games,2)),
            "old": sum(game in old_union for game in games)}


def _high(grades):
    return any(0 < grade <= 3 for grade in grades)


def _wilson95(successes, n):
    z = 1.959963984540054
    rate = successes / n
    denominator = 1 + z*z/n
    center = (rate + z*z/(2*n)) / denominator
    radius = z * math.sqrt(rate*(1-rate)/n + z*z/(4*n*n)) / denominator
    return [max(0., center-radius), min(1., center+radius)]


def summarize(records, control=None):
    n = len(records)
    if n == 0 or any(a["draw"] >= b["draw"] for a,b in zip(records,records[1:])):
        raise ValueError("empty or unordered draw history")
    counts = Counter()
    high = []
    top = []
    fourth_rounds = any_rounds = 0
    for row in records:
        grades = row["grades"]
        if len(grades) != 10 or any(not 0 <= g <= 5 for g in grades):
            raise ValueError(f"invalid award grades at {row['draw']}")
        counts.update(grades)
        high.append(_high(grades))
        fourth_rounds += any(0 < g <= 4 for g in grades)
        any_rounds += any(grades)
        for slot, (game,g) in enumerate(zip(row["games"],grades,strict=True),1):
            if 0 < g <= 3:
                top.append({"draw":row["draw"], "slot":slot, "grade":g,
                            "numbers":[i+1 for i in range(45) if (game>>i)&1]})
    raw = [row["rawCounts"] for row in records]
    known = [c for c in raw if c is not None]
    if len(known) not in (0,n) or any(len(c) != 6 for c in known):
        raise ValueError("incomplete raw prize counts")
    high_rounds = sum(high)
    high_raw = sum(sum(c[1:4])>0 for c in known) if known else None
    stats = {"counts":[counts[g] for g in range(1,6)], "highRounds":high_rounds,
             "rawHighRounds":high_raw, "fourthRounds":fourth_rounds, "anyRounds":any_rounds,
             "firstHigh":sum(high[:n//2]), "lastHigh":sum(high[n//2:]),
             "meanBalls":sum(r["structure"]["balls"] for r in records)/n,
             "meanPairOverlap":sum(r["structure"]["shared"] for r in records)/(n*45),
             "meanMatchesOldUnion":sum(r["structure"]["old"] for r in records)/n, "top":top,
             "rawFifth400":sum(c[5]>=400 for c in known) if known else None,
             "rawMeanFifth":sum(c[5] for c in known)/n if known else None,
             "highRoundRateWilson95":_wilson95(high_rounds,n)}
    if control is not None:
        gained = lost = 0
        for current, row, ref in zip(high,records,control,strict=True):
            if row["draw"] != ref["draw"]:
                raise ValueError("unpaired control dates")
            reference = _high(ref["grades"])
            gained += current and not reference
            lost += reference and not current
        discordant = gained+lost
        tail = sum(math.comb(discordant,k) for k in range(min(gained,lost)+1))
        p_value = min(1., 2*tail / (2**discordant))
        stats["paired"] = {"onlyMethod":gained, "onlyControl":lost,
                           "ppDifference":100*(gained-lost)/n, "exactTwoSidedMcNemar":p_value,
                           "adjustedFor20":min(1.,20*p_value)}
    return stats
