"""Measure exact five-or-six main-ball coverage of 12,000-game portfolios."""

import hashlib
import heapq
import json
import math
import os
import platform
import random
import runpy
from itertools import islice
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "1001-1250-rolling-weight-power-20261201" / "replay.py"
previous = runpy.run_path(str(PREVIOUS))
DRAW = 1001
SIZE = previous["POOL_SIZE"]
TOTAL = math.comb(45, 6)
BALLS = range(45)
BITS = tuple(1 << n for n in BALLS)
POWERS = {"uniform": 0, "sqrt": .5, "linear": 1, "squared": 2}
INITIAL_SEED = DRAW * previous["SEED_STEP"] + previous["FREQUENCY_SEED"]
ORDER_SEED = INITIAL_SEED ^ 0x5A17
PROPOSAL_SEED = INITIAL_SEED ^ 0x3D89
CHOOSE = [[math.comb(n, k) for n in BALLS] for k in range(7)]


def save_new(name, data):
    with (ROOT / name).open("x") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")


def mask_digest(masks):
    digest = hashlib.sha256()
    for mask in sorted(masks):
        digest.update(mask.to_bytes(6, "little"))
    return digest.hexdigest()


def six_balls(mask):
    return [n for n, bit in enumerate(BITS) if bit & mask]


def rank(balls):
    return sum(CHOOSE[k][n] for k, n in enumerate(balls, start=1))


def neighbors(mask):
    # Rank the center and each one-ball substitution in the dense space 0..C(45,6)-1.
    balls = six_balls(mask)
    center = rank(balls)
    result = [center]
    for removed, ball in enumerate(balls):
        five = balls[:removed] + balls[removed + 1:]
        offset = sum(CHOOSE[i + 2][n] for i, n in enumerate(five))
        start = 0
        for i, stop in enumerate((*five, 45)):
            column = CHOOSE[i + 1]
            result.extend(offset + column[n] for n in range(start, stop) if n != ball)
            if i < 5:
                offset += CHOOSE[i + 1][stop] - CHOOSE[i + 2][stop]
            start = stop + 1
    return result


def direct_coverage(pool):
    # Separate enumeration in original 45-bit masks, independent of rank and swap bookkeeping.
    outcomes = set(pool)
    for game in pool:
        outside = [bit for bit in BITS if not game & bit]
        for n in six_balls(game):
            five = game ^ BITS[n]
            outcomes.update(five | bit for bit in outside)
    return len(outcomes)


def coverage_counts(pool):
    # At most 235 distinct games can cover any one outcome, so one byte is sufficient.
    counts = bytearray(TOTAL)
    for game in pool:
        for outcome in neighbors(game):
            counts[outcome] += 1
    assert sum(counts) == 235 * SIZE
    return counts


def improve(base, original_counts, initial_covered, order, weights):
    counts = original_counts.copy()
    pool = set(base)
    rng = random.Random(PROPOSAL_SEED)
    covered = initial_covered
    accepted = duplicate = 0
    for slot in order:
        # Reuse the same 45 independent exponential clocks in every arm for this slot.
        # Ordering Exp(rate=w) clocks samples weighted balls without replacement.
        keys = [-math.log1p(-rng.random()) / w for w in weights]
        proposed = sum(BITS[n] for n in heapq.nsmallest(6, BALLS, key=keys.__getitem__))
        if proposed in pool:
            duplicate += 1
            continue
        old = base[slot]
        removed = neighbors(old)
        lost = 0
        for outcome in removed:
            counts[outcome] -= 1
            lost += counts[outcome] == 0
        added = neighbors(proposed)
        gained = sum(counts[outcome] == 0 for outcome in added)
        if gained > lost:
            for outcome in added:
                counts[outcome] += 1
            pool.remove(old)
            pool.add(proposed)
            covered += gained - lost
            accepted += 1
        else:
            for outcome in removed:
                counts[outcome] += 1
    assert len(pool) == SIZE and sum(counts) == SIZE * 235
    assert covered == TOTAL - counts.count(0) == direct_coverage(pool)
    return {"attempts": len(order), "accepted": accepted, "duplicatesSkipped": duplicate,
            "poolSha256": mask_digest(pool), "covered": covered, "probabilityPct": 100 * covered / TOTAL,
            "gainOutcomes": covered - initial_covered, "gainPercentagePoints": 100 * (covered - initial_covered) / TOTAL}


def main():
    source = previous["SOURCE"]
    with source.open("rb") as f:
        training_bytes = list(islice(f, DRAW - 1))
    history = []
    for expected, line in enumerate(training_bytes, 1):
        number, *balls = map(int, line.split())
        assert number == expected and len(balls) == len(set(balls)) == 7 and all(1 <= n <= 45 for n in balls)
        history.append(balls)
    assert len(history) == DRAW - 1
    rates = previous["rates_before"](history)
    weights = {arm: [v ** power for v in rates] for arm, power in POWERS.items()}
    save_new("plan.json", {
        "purpose": "one historical input snapshot; exact structural coverage; no target draw or payout evaluation",
        "designRoundExcludedFromIndependentFinal": DRAW, "inputRoundsInclusive": [1, DRAW - 1], "size": SIZE,
        "inputPrefixSha256": hashlib.sha256(b"".join(training_bytes)).hexdigest(),
        "inputRelativeToLotto": str(source.relative_to(ROOT.parent)), "rates": rates, "powers": POWERS,
        "initialSeedAllArms": INITIAL_SEED, "priorLinearReference": str(PREVIOUS.relative_to(ROOT.parent)),
        "slotOrderSeed": ORDER_SEED, "proposalSeedAllArms": PROPOSAL_SEED, "attemptsPerArm": SIZE,
        "swapDesign": "all arms start at identical prior linear pool, visit each initial slot once in common shuffled order; exponential keys shared per proposal; duplicate proposals consume a trial; accept strict net gain only",
        "metric": "unique 6-ball results covered by at least 5 main-ball matches, divided by C(45,6)",
        "python": platform.python_version(), "codeSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "dependencySha256": {p.name + '@' + p.parent.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in (PREVIOUS, previous["PREVIOUS"])},
    })
    # Compare the dense indices against explicit one-ball substitutions at both ends and in the interior.
    for balls in ([0,1,2,3,4,5], [39,40,41,42,43,44], [1,7,14,25,30,42]):
        mask = sum(BITS[n] for n in balls)
        expected = {rank(balls)}
        for old in balls:
            for new in BALLS:
                if new not in balls:
                    expected.add(rank(sorted((set(balls) - {old}) | {new})))
        actual = neighbors(mask)
        assert len(actual) == len(expected) == 235 and set(actual) == expected
    base = sorted(previous["make_pool"](weights["linear"], INITIAL_SEED)[0])
    original_counts = coverage_counts(base)
    original = TOTAL - original_counts.count(0)
    assert original == direct_coverage(base)
    order = list(range(SIZE))
    random.Random(ORDER_SEED).shuffle(order)
    initial, replacements = {}, {}
    with (ROOT / "arms.jsonl").open("x") as log:
        for arm in POWERS:
            if arm == "linear":
                start, n = base, original
            else:
                start, _ = previous["make_pool"](weights[arm], INITIAL_SEED)
                n = direct_coverage(start)
            assert len(start) == SIZE
            initial[arm] = {"covered": n, "probabilityPct": 100 * n / TOTAL, "poolSha256": mask_digest(start)}
            replacements[arm] = improve(base, original_counts, original, order, weights[arm])
            row = {"arm": arm, "standaloneInitial": initial[arm], "swapFromLinear": replacements[arm]}
            log.write(json.dumps(row) + "\n")
            log.flush()
            os.fsync(log.fileno())
            print(arm, n, replacements[arm]["covered"], flush=True)
    uniform_average = -math.expm1(sum(math.log1p(-235 / (TOTAL - i)) for i in range(SIZE)))
    summary = {"status": "complete", "draw": DRAW, "gamesPerPool": SIZE, "possibleDraws": TOTAL,
               "uniformRandomPortfolioMeanPct": 100 * uniform_average, "unionBoundPct": 100 * SIZE * 235 / TOTAL,
               "standaloneInitial": initial, "swapFromCommonLinear": replacements,
               "verification": "every final union recounted independently with 45-bit masks; multiplicities, sizes and incremental gains checked"}
    save_new("summary.json", summary)
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
