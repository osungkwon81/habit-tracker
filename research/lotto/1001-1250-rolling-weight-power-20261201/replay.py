"""Retrospective raw-pool comparison. Run once per fresh output directory."""

import hashlib
import json
import math
import os
import platform
import random
import runpy
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "1001-1250-frozen-score-band-20261201" / "replay.py"
shared = runpy.run_path(str(PREVIOUS))
load_draws, grade = shared["load_draws"], shared["grade"]
SOURCE, POOL_SIZE = shared["SOURCE"], shared["POOL_SIZE"]
FIRST, LAST = 1001, 1250
WINDOWS = [(16, .20, 32), (52, .25, 52), (156, .25, 90), (None, .30, 160)]
ARMS = ("uniform", "linear", "squared")
FREQUENCY_SEED = 0x145B2
CONTROL_SEED = 0x16BF1
SEED_STEP = 1_000_003
BOOTSTRAP_SEED = 20261201


def save_new(name, value):
    with (ROOT / name).open("x") as out:
        json.dump(value, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")


def rates_before(history):
    rates = [0.] * 45
    for window, mix, prior in WINDOWS:
        size = min(window or len(history), len(history))
        hits = [0] * 45
        for balls in history[-size:]:
            for n in balls[:6]:
                hits[n - 1] += 1
        for i, count in enumerate(hits):
            rates[i] += (count + prior * (6 / 45)) / (size + prior) * mix
    assert math.isclose(sum(rates), 6) and min(rates) > 0
    return rates


def make_pool(weights, seed):
    cumulative = list(accumulate(weights))
    total = cumulative[-1]
    rng = random.Random(seed)
    bits = shared["BITS"]
    masks = set()
    attempts = 0
    while len(masks) < POOL_SIZE:
        mask = 0
        while mask.bit_count() < 6:
            index = bisect_right(cumulative, rng.random() * total, hi=len(bits) - 1)
            mask |= bits[index]
        masks.add(mask)
        attempts += 1
    return masks, attempts


def paired_summary(rows, arm, reference, grade_limit):
    differences = [sum(r[arm]["grades"][1:grade_limit + 1]) -
                   sum(r[reference]["grades"][1:grade_limit + 1]) for r in rows]
    rng = random.Random(BOOTSTRAP_SEED)
    means = sorted(sum(rng.choices(differences, k=len(rows))) / len(rows) for _ in range(10_000))
    comparison = {
        "totalDifference": sum(differences), "meanDifferencePerDraw": sum(differences) / len(rows),
        "ahead": sum(d > 0 for d in differences), "tied": differences.count(0),
        "behind": sum(d < 0 for d in differences), "pairedBootstrap95": [means[249], means[9749]],
    }
    if arm == "squared" and grade_limit == 4:
        comparison["pairedBootstrap97.5"] = [means[124], means[9874]]
    return comparison


def main():
    draws = load_draws()
    input_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    plan = {
        "purpose": "Retrospective exploratory raw-pool comparison only",
        "roundsExcludedFromIndependentFinalInclusive": [FIRST, LAST], "poolSizePerArm": POOL_SIZE,
        "training": "before target T use only main balls from draws 1 to T-1",
        "windowsSizeMixPrior": WINDOWS, "score": "sum of mix * (count + prior * 6/45) / (size + prior); no rounding",
        "arms": {"uniform": "w=1", "linear": "w=score", "squared": "w=score squared"},
        "candidateSampling": "six distinct numbers, inverse-CDF draws and reject repeats; reject duplicate games within arm",
        "scoreSumFilter": False, "finalSelection": False, "appRuntime": False,
        "seedByRound": {"linearAndSquared": "0x145B2 + T * 1000003", "uniform": "0x16BF1 + T * 1000003"},
        "primary": "number of grade 4 or better games per pool", "secondary": "number of grade 3 or better games per pool",
        "comparison": "paired round differences, squared minus linear and squared minus uniform; linear vs uniform for context",
        "uncertainty": "exploratory paired bootstrap, resample entire rounds, 10000 replicates, seed 20261201, nearest-rank percentiles; primary squared comparisons also use Bonferroni 97.5% intervals",
        "inputPathRelativeToLotto": str(SOURCE.relative_to(ROOT.parent)), "inputSha256": input_hash,
        "codeSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "sharedLoadAndGradePath": str(PREVIOUS.relative_to(ROOT.parent)),
        "sharedLoadAndGradeSha256": hashlib.sha256(PREVIOUS.read_bytes()).hexdigest(),
        "python": platform.python_version(),
    }
    save_new("plan.json", plan)
    rows = []
    with (ROOT / "rounds.jsonl").open("x") as out:
        for draw in range(FIRST, LAST + 1):
            rates = rates_before(draws[:draw - 1])
            if draw == FIRST:
                assert rates == shared["frozen_weights"](draws[:draw - 1])
            weights = {"uniform": [1.] * 45, "linear": rates, "squared": [v * v for v in rates]}
            pools = {}
            row = {"draw": draw, "historyThrough": draw - 1, "ratesByNumber": rates}
            for arm in ARMS:
                seed = draw * SEED_STEP + (CONTROL_SEED if arm == "uniform" else FREQUENCY_SEED)
                masks, attempts = make_pool(weights[arm], seed)
                pools[arm] = masks
                row[arm] = {"seed": seed, "size": len(masks), "attempts": attempts}
            outcome = draws[draw - 1]
            for arm in ARMS:
                row[arm]["grades"] = grade(pools[arm], outcome)
            out.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/{LAST - FIRST + 1} draws", flush=True)

    summary = {"status": "complete", "draws": len(rows), "gamesPerArm": len(rows) * POOL_SIZE,
               "gradesIndex": "0 = no prize, 1-5 = exact grade", "arms": {}, "paired": {}}
    for arm in ARMS:
        totals = [sum(row[arm]["grades"][i] for row in rows) for i in range(6)]
        assert sum(totals) == len(rows) * POOL_SIZE
        summary["arms"][arm] = {
            "grades": totals, "grade4OrBetter": sum(totals[1:5]), "grade3OrBetter": sum(totals[1:4]),
            "roundsWithGrade3OrBetter": sum(sum(row[arm]["grades"][1:4]) > 0 for row in rows),
        }
    for arm, reference in [("squared", "linear"), ("squared", "uniform"), ("linear", "uniform")]:
        summary["paired"][f"{arm}-{reference}"] = {
            f"grade{limit}OrBetter": paired_summary(rows, arm, reference, limit) for limit in (4, 3)
        }
    summary["roundsSha256"] = hashlib.sha256((ROOT / "rounds.jsonl").read_bytes()).hexdigest()
    save_new("summary.json", summary)
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
