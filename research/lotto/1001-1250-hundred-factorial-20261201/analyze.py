"""Round-paired analysis; a retained jackpot requires all six main numbers in one ticket."""
from collections import Counter
from functools import lru_cache
from math import comb, sqrt


CONTROLS = ("tournament", "random")
REPLICATES = 3


def _wilson(hits, draws):
    if not draws:
        return None
    z = 1.959963984540054
    p = hits / draws
    den = 1 + z*z/draws
    centre = (p + z*z/(2*draws))/den
    half = z*sqrt(p*(1-p)/draws + z*z/(4*draws*draws))/den
    return [max(0.,centre-half), min(1.,centre+half)]


@lru_cache(maxsize=None)
def _exact_flip(n1, n2, n3, magnitude):
    ways = {0:1}
    for size,n in ((1,n1),(2,n2),(3,n3)):
        if not n:
            continue
        new = Counter()
        for positive in range(n+1):
            subtotal = size * (2*positive-n)
            multiplicity = comb(n,positive)
            for previous,count in ways.items():
                new[previous+subtotal] += count*multiplicity
        ways = new
    return sum(count for score,count in ways.items() if abs(score)>=magnitude) / (2**(n1+n2+n3))


def _paired(method, control, comparisons):
    delta = [a-b for a,b in zip(method,control,strict=True)]
    discordant = Counter(abs(d) for d in delta if d)
    total = sum(delta)
    probability = _exact_flip(discordant[1],discordant[2],discordant[3],abs(total))
    return {"deltaPP":100*total/(len(delta)*REPLICATES), "discordantDraws":sum(discordant.values()),
            "gainedDraws":sum(d>0 for d in delta), "lostDraws":sum(d<0 for d in delta),
            "signFlipTwoSided":probability, "bonferroni200":min(1.,probability*comparisons)}


def _raw(rows,source):
    counts = [[r["replicas"][s][source]["raw"] for r in rows] for s in range(REPLICATES)]
    if any(len(c)!=6 or min(c)<0 or sum(c)!=12000 or c[1]>1 for rep in counts for c in rep):
        raise ValueError(f"invalid 12,000-ticket pool counts for {source}")
    jackpot_draws = [[r["draw"] for r,c in zip(rows,rep,strict=True) if c[1]] for rep in counts]
    return {"jackpotRounds":[len(v) for v in jackpot_draws], "jackpotDraws":jackpot_draws,
            "uniqueJackpotDraws":sorted(set().union(*jackpot_draws)),
            "rawHighRounds":[sum(sum(c[1:4])>0 for c in rep) for rep in counts],
            "fifth400to500":[sum(400<=c[5]<=500 for c in rep) for rep in counts],
            "fifth400plus":[sum(c[5]>=400 for c in rep) for rep in counts],
            "below200":[sum(c[5]<200 for c in rep) for rep in counts],
            "meanFifth":[sum(c[5] for c in rep)/len(rep) for rep in counts]}


def _cell(rows,source,method,raw):
    fields = ("fourthRounds","anyRounds","firstJackpot","lastJackpot","firstHigh","lastHigh")
    stats = {k:[0]*REPLICATES for k in fields}
    counts = [[0]*5 for _ in range(REPLICATES)]
    jackpot_draws = [[] for _ in range(REPLICATES)]
    high_draws = [[] for _ in range(REPLICATES)]
    totals, witnesses = [], []
    for i,r in enumerate(rows):
        draw = r["draw"]
        half = "first" if i<len(rows)//2 else "last"
        any_jackpots = 0
        for seed,rep in enumerate(r["replicas"]):
            rec = rep[source]["choices"][method]
            games,grades = rec["games"],rec["grades"]
            if len(grades)!=10 or len(games)!=10 or len(set(games))!=10:
                raise ValueError(f"incomplete selections at {draw}/{seed}/{source}/{method}")
            best = 6
            for slot,(g,m) in enumerate(zip(grades,games,strict=True),1):
                if not 0<=g<=5:
                    raise ValueError(f"invalid grade {g} at {draw}/{seed}/{source}/{method}")
                if not g:
                    continue
                counts[seed][g-1] += 1
                best = min(best,g)
                if g<=3:
                    witnesses.append({"draw":draw, "seed":seed, "slot":slot, "grade":g,
                                      "numbers":[j+1 for j in range(45) if m & (1<<j)]})
            if best==1:
                if not rep[source]["raw"][1] or grades.count(1)!=1:
                    raise ValueError(f"impossible final jackpot at {draw}/{seed}/{source}/{method}")
                jackpot_draws[seed].append(draw)
                stats[half+"Jackpot"][seed] += 1
                any_jackpots += 1
            if best<=3:
                high_draws[seed].append(draw)
                stats[half+"High"][seed] += 1
            stats["fourthRounds"][seed] += best<=4
            stats["anyRounds"][seed] += best<=5
        totals.append(any_jackpots)
    jackpot = [len(d) for d in jackpot_draws]
    high = [len(d) for d in high_draws]
    eligible = raw["jackpotRounds"]
    stats.update({"jackpot":jackpot, "jackpotDraws":jackpot_draws, "uniqueJackpotDraws":sorted(set().union(*jackpot_draws)),
                  "seedsWithJackpot":sum(x>0 for x in jackpot),
                  "conditionalJackpot":[x/n if n else None for x,n in zip(jackpot,eligible,strict=True)],
                  "jackpotRateWilson95":[_wilson(x,len(rows)) for x in jackpot],
                  "conditionalJackpotWilson95":[_wilson(x,n) for x,n in zip(jackpot,eligible,strict=True)],
                  "high":high, "uniqueHighDraws":sorted(set().union(*high_draws)),
                  "seedsWithHigh":sum(x>0 for x in high), "counts":counts, "top":witnesses, "paired":{}})
    return stats,totals


def _leaders(cells,sources,methods,field):
    best = max(sum(cells[source][method][field]) for source in sources for method in methods)
    if best==0:
        return []
    return [{"source":s,"method":m} for s in sources for m in methods if sum(cells[s][m][field])==best]


def summarize(rows,sources,methods):
    if (len(sources)!=10 or len(methods)!=10 or [r["draw"] for r in rows]!=list(range(1001,1251))
        or any(len(r["replicas"])!=REPLICATES for r in rows)):
        raise ValueError("expected ten sources, ten selectors and three replicates of 250 consecutive draws")
    comparisons = len(sources)*len(methods)*len(CONTROLS)
    raw, cells = {}, {}
    for s in sources:
        raw[s] = _raw(rows,s)
        totals,cells[s] = {},{}
        for m in (*methods,*CONTROLS):
            cells[s][m],totals[m] = _cell(rows,s,m,raw[s])
        for m in methods:
            cells[s][m]["paired"] = {c:_paired(totals[m],totals[c],comparisons) for c in CONTROLS}
    return {"raw":raw, "cells":cells, "jackpotLeaders":_leaders(cells,sources,methods,"jackpot"),
            "earlyJackpotLeaders":_leaders(cells,sources,methods,"firstJackpot"),
            "upperLeaders":_leaders(cells,sources,methods,"high"),
            "statistics":"Primary: exact grade 1 in a ten-game batch; average the three seed hit indicators within each independent draw. Conditional retention uses raw pools actually containing the winning ticket (zero opportunities => null). Separate per-seed Wilson intervals are descriptive. Paired differences use the difference in number of seeds hitting on each draw; exact sign randomization assumes sign exchangeability and clips Bonferroni adjustment over 200 comparisons at 1. With no positive jackpot counts, leave primary leaders empty. Grades 1 to 3 are secondary. Seed repetitions are not additional independent draws."}
