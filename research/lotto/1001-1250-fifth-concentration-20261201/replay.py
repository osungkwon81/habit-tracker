"""Test whether pre-draw frequency ranks help reach 400 exact fifth prizes in 12,000 raw games."""

import hashlib
import json
import math
import os
import platform
import random
import runpy
import statistics
import traceback
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from null_stats import exact_fifth, signal_test, ticket_planes


ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "1001-1250-rolling-weight-power-20261201"
shared = runpy.run_path(str(PREVIOUS / "replay.py"))
FIRST, LAST, SIZE = 1001, 1250, 12_000
REPLICATES = 1024
BALLS = tuple(range(45))
SLOT_WEIGHTS = [3.] * 15 + [1.] * 30


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open("x") as out:
        json.dump(value, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")


def quantile(items, q):
    return sorted(items)[math.ceil(q * len(items)) - 1]


def stats(values):
    return {
        "mean": statistics.mean(values), "median": statistics.median(values),
        "min": min(values), "max": max(values), "p10": quantile(values, .10),
        "atLeast400": sum(v >= 400 for v in values), "from400Through500": sum(400 <= v <= 500 for v in values),
        "atLeast500": sum(v >= 500 for v in values), "below200": sum(v < 200 for v in values),
    }


def permuted_positions(order, winning):
    positions = {ball: index for index, ball in enumerate(order)}
    return [positions[ball] for ball in winning]


def direct_count(pool, positions):
    mask = sum(1 << pos for pos in positions)
    return sum((mask & ticket).bit_count() == 3 for ticket in pool)


def simulate(output):
    reference = PREVIOUS / "rounds.jsonl"
    old_summary = json.loads((PREVIOUS / "summary.json").read_bytes())
    assert sha(reference) == old_summary["roundsSha256"]
    saved = [json.loads(line) for line in reference.read_bytes().splitlines()]
    assert [r["draw"] for r in saved] == list(range(FIRST, LAST + 1))
    draws = shared["load_draws"]()
    save(output / "plan.json", {
        "scope": "retrospective design on previously examined rounds, no operating settings change",
        "roundsExcludedFromIndependentFinalInclusive": [FIRST, LAST], "input": str(shared["SOURCE"].relative_to(ROOT.parent)),
        "inputSha256": sha(shared["SOURCE"]), "referenceResultsSha256": sha(reference),
        "fileHashes": {str(p.relative_to(ROOT.parent)): sha(p) for p in
                       (Path(__file__), ROOT / "null_stats.py", PREVIOUS / "replay.py", shared["PREVIOUS"])},
        "python": platform.python_version(), "poolSize": SIZE,
        "focus": "rank 1..45 by unrounded prior-only smoothed frequency rates descending; numeric ascending for ties; top 15 get weight 3 and other 30 get 1",
        "seed": "0x145B2 + draw*1000003; blind number permutation xor 0x624901; null scenario samples xor 0x7135AB",
        "generation": "one weighted pool on anonymous slots; relabel it for scored top fifteen and pre-draw blind permutation to preserve all ticket overlap",
        "primary": "draws with >=400 exact-fifth (exactly 3 main matches) games out of 12000; one-sided matched permutation comparison",
        "secondary": ["400..500 inclusive", ">=500", "mean", "median", "10th percentile", "below 200", "top-15 next-draw main matches"],
        "controls": "saved rolling linear and uniform baselines plus equally concentrated blind group; 1024 random relabeling-equivalent result sequences of 250 rounds each",
        "nullMethod": "for each round, uniformly sample six anonymous winning slots per null replicate. Equivalent to randomly permuting the same pool labels against the observed result. Null quantiles use nearest ranks",
        "top15Signal": "sum of top-group winning counts; one-sided upper-tail probability under independent uniform draws; secondary diagnostic",
    })
    rows = []
    null400 = [0] * REPLICATES
    null500 = [0] * REPLICATES
    with (output / "rounds.jsonl").open("x") as log:
        for draw, previous in zip(range(FIRST, LAST + 1), saved):
            rates = shared["rates_before"](draws[:draw - 1])
            assert previous["historyThrough"] == draw - 1 and previous["ratesByNumber"] == rates
            rank = sorted(BALLS, key=lambda b: (-rates[b], b))
            order = sorted(rank[:15]) + sorted(rank[15:])
            seed = 0x145B2 + draw * 1_000_003
            blind_order = list(BALLS)
            random.Random(seed ^ 0x624901).shuffle(blind_order)
            pool, attempts = shared["make_pool"](SLOT_WEIGHTS, seed)
            assert len(pool) == SIZE
            planes = ticket_planes(pool)
            winning = [n - 1 for n in draws[draw - 1][:6]]
            score_positions = permuted_positions(order, winning)
            blind_positions = permuted_positions(blind_order, winning)
            scored = exact_fifth(planes, score_positions)
            blind = exact_fifth(planes, blind_positions)
            assert scored == direct_count(pool, score_positions) and blind == direct_count(pool, blind_positions)
            rng = random.Random(seed ^ 0x7135AB)
            null_counts = []
            for i in range(REPLICATES):
                value = exact_fifth(planes, rng.sample(BALLS, 6))
                null400[i] += value >= 400
                null500[i] += value >= 500
                null_counts.append(value)
            hits = [len(set(winning).intersection(rank[start:start + 15])) for start in (0, 15, 30)]
            assert sum(hits) == 6
            row = {"draw": draw, "historyThrough": draw - 1, "poolSeed": seed, "generationAttempts": attempts,
                   "top15": [n + 1 for n in rank[:15]], "blindGroup": [n + 1 for n in blind_order[:15]],
                   "mainMatchesByScoreThird": hits, "exactFifth": {
                       "uniform": previous["uniform"]["grades"][5], "priorLinear": previous["linear"]["grades"][5],
                       "scoreFocus": scored, "blindFocus": blind},
                   "nullMeanExactFifth": statistics.mean(null_counts),
                   "nullDrawsAtLeast400": sum(n >= 400 for n in null_counts),
                   "nullDrawsAtLeast500": sum(n >= 500 for n in null_counts)}
            rows.append(row)
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
    arms = {arm: stats([r["exactFifth"][arm] for r in rows]) for arm in rows[0]["exactFifth"]}
    def scenario_summary(values, observed):
        return {"expectedHitDraws": statistics.mean(values),
                "central95NullRangeOfHitDraws": [quantile(values, .025), quantile(values, .975)],
                "observedMinusExpected": observed - statistics.mean(values),
                "monteCarloOneSidedUpperP": (1 + sum(v >= observed for v in values)) / (len(values) + 1)}
    totals = [sum(r["mainMatchesByScoreThird"][i] for r in rows) for i in range(3)]
    save(output / "summary.json", {
        "status": "complete", "draws": len(rows), "gamesPerArmPerDraw": SIZE, "arms": arms,
        "matchedNullReplicates": REPLICATES,
        "randomFocus400": scenario_summary(null400, arms["scoreFocus"]["atLeast400"]),
        "randomFocus500": scenario_summary(null500, arms["scoreFocus"]["atLeast500"]),
        "nullMeanExactFifth": statistics.mean(r["nullMeanExactFifth"] for r in rows),
        "topMiddleBottomMainHits": totals, "topMiddleBottomMeanHits": [n / len(rows) for n in totals],
        "scoreSignal": signal_test(totals[0], len(rows)), "roundsSha256": sha(output / "rounds.jsonl"),
    })


if __name__ == "__main__":
    output = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    output.mkdir()
    print(output, flush=True)
    try:
        simulate(output)
    except BaseException:
        save(output / "failure.json", {"status": "incomplete", "cause": traceback.format_exc()})
        raise
