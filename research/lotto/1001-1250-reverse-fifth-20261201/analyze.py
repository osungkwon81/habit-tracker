"""Paired retrospective evaluation of 12,000-ticket pools; draws are the sampling units."""
import math
import statistics
from collections import Counter
from functools import lru_cache


SEEDS = 3
SIZE = 12000


def band(value):
    return 400 <= value <= 500


def metrics(fifths, jackpots):
    return {
        "fifth400to500": [sum(map(band, seed)) for seed in fifths],
        "fifth400plus": [sum(x >= 400 for x in seed) for seed in fifths],
        "fifth500plus": [sum(x >= 500 for x in seed) for seed in fifths],
        "below200": [sum(x < 200 for x in seed) for seed in fifths],
        "meanFifth": [statistics.mean(seed) for seed in fifths],
        "medianFifth": [statistics.median(seed) for seed in fifths],
        "minFifth": [min(seed) for seed in fifths], "maxFifth": [max(seed) for seed in fifths],
        "jackpot": [sum(seed) for seed in jackpots],
        "jointBand": [sum(j and band(x) for j,x in zip(js,fs,strict=True))
                      for js,fs in zip(jackpots,fifths,strict=True)],
    }


def delta(a,b):
    return [x-y for x,y in zip(a,b,strict=True)]


def _validate_grades(c):
    if (len(c)!=6 or min(c)<0 or sum(c)!=SIZE or c[1] not in (0,1)
            or not all(isinstance(x,int) for x in c)):
        raise ValueError(f"invalid raw grade counts {c}")


def lead(keys,score):
    best = max((score(key) for key in keys),default=None)
    return [{"parent":p,"recipe":r} for p,r in keys if score((p,r)) == best]


@lru_cache(maxsize=None)
def _lower_cp(count, n):
    if count == 0:
        return 0.0
    combinations = [math.comb(n,i) for i in range(count,n+1)]
    # Joint coverage for the 6 Bernoulli tail probabilities of a signed three-seed difference.
    alpha = .05 / (2 * 2 * SEEDS)
    low,high = 0.,1.
    for _ in range(52):
        mid = (low+high)/2
        right = math.fsum(c*mid**i*(1-mid)**(n-i) for i,c in enumerate(combinations,count))
        if right < alpha: low=mid
        else: high=mid
    return (high+low)/2


def paired_band(differences,comparisons):
    n=len(differences)
    magnitudes=Counter(abs(x) for x in differences if x)
    # Convolve the exact signed-sum distribution once per nonzero magnitude.
    ways={0:1}
    for size,num in magnitudes.items():
        nxt=Counter()
        shifts=[((2*k-num)*size, math.comb(num,k)) for k in range(num+1)]
        for subtotal,multiplicity in ways.items():
            for shift,weight in shifts:
                nxt[subtotal+shift]+=multiplicity*weight
        ways=nxt
    observed=sum(differences)
    p=sum(v for subtotal,v in ways.items() if abs(subtotal)>=abs(observed))/sum(ways.values())
    lo=hi=0.
    for k in range(1,SEEDS+1):
        pos=sum(x>=k for x in differences)
        neg=sum(x<=-k for x in differences)
        lo+=_lower_cp(pos,n) - (1.-_lower_cp(n-neg,n))
        hi+=(1.-_lower_cp(n-pos,n)) - _lower_cp(neg,n)
    return {"draws":n,"deltaPP":100*observed/(SEEDS*n),
            "positiveDraws":sum(x>0 for x in differences),"negativeDraws":sum(x<0 for x in differences),
            "conservative95PP":[max(-100.,100*lo/SEEDS), min(100.,100*hi/SEEDS)],
            "signFlipTwoSided":p,"bonferroni100":min(1.,comparisons*p)}


def _case(rows,p,r,parent_fifths,parent_jack,base,comparisons):
    fifths=[[] for _ in range(SEEDS)]
    jacks=[[] for _ in range(SEEDS)]
    overlaps=[[] for _ in range(SEEDS)]
    events=[]
    diff=[]
    for index,row in enumerate(rows):
        day_change=0
        for seed,rep in enumerate(row["replicas"]):
            variant=rep[p]["cases"][r]
            counts=variant["counts"]
            _validate_grades(counts)
            overlap=variant["overlap"]
            if not 0<=overlap<=SIZE:
                raise ValueError(f"invalid pool overlap at {row['draw']}/{p}/{r}")
            old_first=parent_jack[seed][index]
            new_first=counts[1]
            protected=variant["protectedFirst"]
            if protected not in (0,1) or protected and not(old_first and new_first):
                raise ValueError(f"inconsistent protected first at {row['draw']}/{p}/{r}")
            x,y=parent_fifths[seed][index],counts[5]
            if old_first or new_first:
                status=("retained" if new_first else "lost") if old_first else "newFirst"
                events.append({"draw":row["draw"],"seed":seed,"status":status,
                               "oldFifth":x,"newFifth":y,"deltaFifth":y-x,"protectedFirst":int(protected)})
            fifths[seed].append(y)
            jacks[seed].append(new_first)
            overlaps[seed].append(overlap)
            day_change+=int(band(y))-int(band(x))
        diff.append(day_change)
    c=metrics(fifths,jacks)
    for status in ("retained","lost","newFirst"):
        c[status]=[sum(e["seed"]==s and e["status"]==status for e in events) for s in range(SEEDS)]
    c["jackpotEvents"]=events
    c["jackpotDraws"]=sorted({e["draw"] for e in events if e["status"]!="lost"})
    c["retentionFraction"]=[a/b if b else None for a,b in zip(c["retained"],base["jackpot"],strict=True)]
    c["meanSharedTickets"]=[statistics.mean(k) for k in overlaps]
    c["gainBand"]=delta(c["fifth400to500"],base["fifth400to500"])
    c["gain400plus"]=delta(c["fifth400plus"],base["fifth400plus"])
    c["gainMeanFifth"]=delta(c["meanFifth"],base["meanFifth"])
    c["pairedBand"]=paired_band(diff,comparisons)
    opportunity=[e for e in events if e["status"]!="newFirst"]
    by_seed=[[e for e in opportunity if e["seed"]==s] for s in range(SEEDS)]
    c["parentOpportunity"]={
        "count":[len(by_s) for by_s in by_seed],
        "oldFifths":[[e["oldFifth"] for e in by_s] for by_s in by_seed],
        "newFifths":[[e["newFifth"] for e in by_s] for by_s in by_seed],
        "deltas":[[e["deltaFifth"] for e in by_s] for by_s in by_seed],
        "meanDelta":[statistics.mean(e["deltaFifth"] for e in by_s) if by_s else None for by_s in by_seed],
        "beforeBand":[sum(band(e["oldFifth"]) for e in by_s) for by_s in by_seed],
        "afterBand":[sum(band(e["newFifth"]) for e in by_s) for by_s in by_seed],
        "retainedAndBand":[sum(e["status"]=="retained" and band(e["newFifth"]) for e in by_s)
                           for by_s in by_seed],
    }
    halfway=len(rows)//2
    for label,start,end in (("first125",0,halfway),("last125",halfway,len(rows))):
        newband=[sum(map(band,seed[start:end])) for seed in fifths]
        oldband=[sum(map(band,seed[start:end])) for seed in parent_fifths]
        c[label]={"fifth400to500":newband,"parentBand":oldband,"gainBand":delta(newband,oldband),
                  "below200":[sum(n<200 for n in seed[start:end]) for seed in fifths]}
    return c


def summarize(rows, parents, recipes):
    if (len(parents)*len(recipes)!=100 or [r["draw"] for r in rows]!=list(range(1001,1251))
            or any(len(r["replicas"])!=SEEDS for r in rows)):
        raise ValueError("expected 100 variant cases and 250 consecutive three-seed draw records")
    baseline,cells={},{}
    for p in parents:
        raw=[[row["replicas"][seed][p]["parent"] for row in rows] for seed in range(SEEDS)]
        for batch in raw:
            for c in batch: _validate_grades(c)
        pf=[[c[5] for c in seed] for seed in raw]
        pj=[[c[1] for c in seed] for seed in raw]
        base=baseline[p]=metrics(pf,pj)
        base["jackpotDraws"]=[[rows[i]["draw"] for i,j in enumerate(seed) if j] for seed in pj]
        cells[p]={r:_case(rows,p,r,pf,pj,base,len(parents)*len(recipes)) for r in recipes}
    keys=[(p,r) for p in parents for r in recipes]
    def n(k,item): return sum(cells[k[0]][k[1]][item])
    retained=[k for k in keys if sum(baseline[k[0]]["jackpot"])>0 and n(k,"lost")==0]
    leaders={"absoluteBand":lead(keys,lambda k:n(k,"fifth400to500")),
             "gainBand":lead(keys,lambda k:n(k,"gainBand")),
             "retainedAllBand":lead(retained,lambda k:(n(k,"fifth400to500"),-n(k,"below200"))),
             "jointBand":lead(keys,lambda k:n(k,"jointBand")),
             "atLeast400":lead(keys,lambda k:n(k,"fifth400plus")),
             "meanFifth":lead(keys,lambda k:round(n(k,"meanFifth")*len(rows)))}
    def half_key(k):
        x=cells[k[0]][k[1]]["first125"]
        return sum(x["gainBand"]),sum(x["fifth400to500"]),-sum(x["below200"])
    early=lead(keys,half_key)
    chrono=[{**k,"first125":cells[k["parent"]][k["recipe"]]["first125"],
             "last125":cells[k["parent"]][k["recipe"]]["last125"]} for k in early]
    return {"baseline":baseline,"cells":cells,"leaders":leaders,"chronological":chrono,
            "statistics":"Three seeds ordered as baseline/A/B on the same 250 historical draws, and 100 variants reuse original source pools. Rank using the sum of three seed counts, equivalently the mean of the within-draw hit proportion. 400 and 500 inclusive. Parent jackpot opportunities may repeat across variants; never sum them as independent outcomes. Retained means both pools contained the winning six, including donors that regenerated it. Lost and newly generated jackpots are measured on the identical draw/seed. A jackpot and band joint event requires both in the same variant and seed. Paired two-sided exact sign-flip assumes exchangeability of the signed within-draw differences, conditional on their magnitudes; Bonferroni over all 100 comparisons. Unadjusted conservative 95% intervals bound the six exact binomial tails under independent draws. Chronological candidates maximize first-half paired gain, then absolute band hits, then fewer low outcomes, and are described on the latter half. Previously examined draws are exploratory, and the few parent jackpot events cannot establish future retention or prediction."}
