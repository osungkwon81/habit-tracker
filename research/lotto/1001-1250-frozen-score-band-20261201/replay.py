"""Compare two raw 12,000-game pools with the number weights frozen at draw 1000."""

import hashlib
import json
import math
import platform
import random
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "1239-1250-design-20261130" / "draws.tsv"
POOL_SIZE = 12_000
LOW, HIGH = 568, 633
FIRST, LAST = 1001, 1250
BITS = [1 << index for index in range(45)]


def load_draws():
    rows = []
    for expected, line in enumerate(SOURCE.read_text().splitlines(), 1):
        draw, *balls = map(int, line.split())
        if draw != expected or len(balls) != 7 or len(set(balls)) != 7 or not all(1 <= n <= 45 for n in balls):
            raise ValueError(f"Invalid draw {expected}")
        rows.append(balls)
    if len(rows) != LAST:
        raise ValueError("Expected exactly 1,250 draws")
    return rows


def frozen_weights(history):
    assert len(history) == FIRST - 1
    windows = [(16, .20, 32), (52, .25, 52), (156, .25, 90), (1000, .30, 160)]
    rates = [0.] * 45
    for size, mix, prior in windows:
        counts = [0] * 45
        for balls in history[-size:]:
            for n in balls[:6]:
                counts[n - 1] += 1
        for index, count in enumerate(counts):
            rates[index] += (count + prior * (6 / 45)) / (size + prior) * mix
    return rates


def make_pools(seed, cumulative, scores):
    rng = random.Random(seed)
    total_weight = cumulative[-1]
    seen = set()
    baseline, band = [], []
    attempts = 0
    common = 0
    while len(band) < POOL_SIZE:
        mask = points = picked = 0
        while picked < 6:
            index = bisect_right(cumulative, rng.random() * total_weight, hi=44)
            bit = BITS[index]
            if mask & bit:
                continue
            mask |= bit
            points += scores[index]
            picked += 1
        attempts += 1
        if mask in seen:
            continue
        seen.add(mask)
        in_baseline = len(baseline) < POOL_SIZE
        if in_baseline:
            baseline.append(mask)
        if LOW <= points <= HIGH:
            band.append(mask)
            common += int(in_baseline)
    assert len(set(baseline)) == len(set(band)) == POOL_SIZE
    assert common == len(set(baseline).intersection(band))
    return baseline, band, common, len(seen), attempts


def grade(pool, draw):
    winners = sum(BITS[n - 1] for n in draw[:6])
    bonus = BITS[draw[6] - 1]
    counts = [0] * 6  # Index 0 is no prize, indices 1 through 5 are prize grades.
    for game in pool:
        hits = (game & winners).bit_count()
        if hits == 6:
            rank = 1
        elif hits == 5:
            rank = 2 if game & bonus else 3
        else:
            rank = {4: 4, 3: 5}.get(hits, 0)
        counts[rank] += 1
    assert sum(counts) == POOL_SIZE
    return counts


def paired_summary(rows, grade_limit):
    base = [sum(row["baselineGrades"][1:grade_limit + 1]) for row in rows]
    band = [sum(row["bandGrades"][1:grade_limit + 1]) for row in rows]
    differences = [b - a for a, b in zip(base, band)]
    # The sampling unit is one whole paired draw, with its two pools kept together.
    rng = random.Random(20261201)
    means = sorted(sum(rng.choices(differences, k=len(rows))) / len(rows) for _ in range(10_000))
    return {
        "baselineTotal": sum(base), "bandTotal": sum(band),
        "bandMinusBaseline": sum(differences), "meanDeltaPerDraw": sum(differences) / len(rows),
        "meanDeltaPerDrawPairedBootstrap95": [means[249], means[9749]],
        "bandAhead": sum(v > 0 for v in differences), "tie": differences.count(0),
        "bandBehind": sum(v < 0 for v in differences),
        "drawsWithAtLeastOneBaseline": sum(n > 0 for n in base),
        "drawsWithAtLeastOneBand": sum(n > 0 for n in band),
    }


def save_new(name, data):
    with (ROOT / name).open("x") as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
        output.write("\n")


def main():
    draws = load_draws()
    rates = frozen_weights(draws[:FIRST - 1])
    assert math.isclose(sum(rates), 6) and all(v > 0 for v in rates)
    scores = [int(v / (6 / 45) * 100 + .5) for v in rates]
    cumulative = list(accumulate(rates))
    save_new("plan.json", {
        "purpose": "retrospective raw-pool design comparison",
        "evaluationRoundsExcludedFromIndependentFinal": [FIRST, LAST], "rangeIsInclusive": True,
        "trainingRounds": [1, FIRST - 1], "poolSizePerArmPerDraw": POOL_SIZE,
        "scoreBandInclusive": [LOW, HIGH], "calibration": "10th and 90th nearest-rank percentiles of rounded pre-draw score sums, draws 157-1000",
        "scoreFormula": "round half up of 100 * frozen smoothed rate / (6/45) for each number",
        "weightsByNumber1to45": rates, "scoresByNumber1to45": scores,
        "seedFormula": "0x145B2 + round * 1000003", "rng": "Python random.Random, inverse-CDF weighted draws without replacement",
        "baseline": "first 12000 distinct combinations", "band": "first 12000 distinct combinations passing the inclusive band in the same stream",
        "primary": "grade 4 or better count in raw pool", "secondary": "grade 3 or better count in raw pool",
        "uncertainty": "exploratory paired bootstrap over rounds, 10000 replicates, seed 20261201, nearest-rank percentiles",
        "drawInput": str(SOURCE.relative_to(ROOT.parent)), "inputSha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "scriptSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "python": platform.python_version(),
    })
    rows = []
    for draw in range(FIRST, LAST + 1):
        seed = 0x145B2 + draw * 1_000_003
        base, band, common, distinct, attempts = make_pools(seed, cumulative, scores)
        outcome = draws[draw - 1]
        rows.append({
            "draw": draw, "seed": seed, "commonGames": common, "distinctCandidatesSeen": distinct,
            "rawAttempts": attempts, "baselineGrades": grade(base, outcome), "bandGrades": grade(band, outcome),
        })
        if len(rows) % 50 == 0:
            print(f"{len(rows)}/{LAST - FIRST + 1} draws", flush=True)
    totals = {key: [sum(row[key][i] for row in rows) for i in range(6)] for key in ("baselineGrades", "bandGrades")}
    summary = {"draws": len(rows), "gamesPerArm": len(rows) * POOL_SIZE, **totals,
               "grade4OrBetter": paired_summary(rows, 4), "grade3OrBetter": paired_summary(rows, 3),
               "totalCommonGames": sum(row["commonGames"] for row in rows)}
    save_new("results.json", {"status": "complete", "gradesIndex": "0=no prize, 1..5=grade", "summary": summary, "byRound": rows})
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
