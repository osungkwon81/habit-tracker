"""Paired raw-pool backtest with the same pre-draw group and five concentration weights."""

import json
import os
import platform
import random
import runpy
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "1001-1250-five-focus-20261201"
REFERENCE = PREVIOUS / "run-20261201T123135Z-b202535f"
sys.path.insert(0, str(PREVIOUS))
prior = runpy.run_path(str(PREVIOUS / "replay.py"))
joint = runpy.run_path(str(PREVIOUS / "rules.py"))["joint"]
old, engine = prior["old"], prior["engine"]
sha, save = old["sha"], old["save"]
WEIGHTS = (2.50, 2.75, 3.00, 3.25, 3.50)
CASES = tuple(f"{w:.2f}" for w in WEIGHTS)
REFERENCE_CASE = "3.00"
FIRST, LAST = 1001, 1250
SIZE = 12_000
REPLICATES = 1024


def summaries(rows):
    return {case: old["stats"]([r["exactFifth"][case] for r in rows]) for case in CASES}


def rank(stats):
    return sorted(CASES, key=lambda c: (-stats[c]["atLeast400"], stats[c]["below200"],
                                        abs(float(c) - 3), float(c)))


def experiment(output):
    refs_path = REFERENCE / "rounds.jsonl"
    previous_summary = json.loads((REFERENCE / "summary.json").read_bytes())
    previous_plan = json.loads((REFERENCE / "plan.json").read_bytes())
    assert previous_summary["roundsSha256"] == sha(refs_path)
    assert previous_plan["inputSha256"] == sha(engine["SOURCE"])
    for name, expected in previous_plan["references"].items():
        assert sha(ROOT.parent / name) == expected
    refs = [json.loads(line) for line in refs_path.read_bytes().splitlines()]
    assert [r["draw"] for r in refs] == list(range(FIRST, LAST + 1))
    draws = engine["load_draws"]()
    save(output / "plan.json", {
        "scope": "retrospective design on previously examined draws", "excludeFromIndependentFinalInclusive": [FIRST, LAST],
        "inputSha256": previous_plan["inputSha256"], "referenceRowsSha256": sha(refs_path),
        "referencePlanSha256": sha(REFERENCE / "plan.json"), "sourceSha256": sha(Path(__file__)),
        "runtimeSourceHashes": {str(p.relative_to(ROOT.parent)): sha(p) for p in
                                (PREVIOUS / "rules.py", PREVIOUS / "replay.py", prior["TREND_DIR"] / "replay.py",
                                 old["ROOT"] / "replay.py", old["ROOT"] / "null_stats.py",
                                 old["PREVIOUS"] / "replay.py", engine["PREVIOUS"])},
        "python": platform.python_version(), "poolSizePerCasePerDraw": SIZE,
        "focusRule": "prior joint rule unchanged: last 156 main draws; cover triples, one strictly improving four-hit swap",
        "focusWeights": WEIGHTS, "other30Weight": 1, "poolSeed": "0x145B2 + draw * 1000003 for each case",
        "nullSeed": "pool seed xor 0x7135AB: same 1024 sequences of uniform winning slots across five cases",
        "primary": "rounds with >=400 exact fifth (exactly 3 main hits); ties: fewer rounds below 200, closest to prior 3, then lower weight",
        "secondary": ">=500, inclusive 400..500, mean, median, below 200, matched-null expectation at each weight",
        "selection": "rank all 250, also choose by first 125 then describe last 125; not independent confirmation",
        "uncertainty": "paired per-round comparison to 3.00, and one-sided matched null add-one MC p, Bonferroni over 5 weights; previously selected focus rule on this data",
    })
    null_hits = {case: [0] * REPLICATES for case in CASES}
    rows = []
    with (output / "rounds.jsonl").open("x") as log:
        for ref in refs:
            draw = ref["draw"]
            assert ref["historyThrough"] == draw - 1
            # A 1-based draw T sits at index T-1; exclude that index and remove the bonus.
            window = [tuple(n - 1 for n in balls[:6]) for balls in draws[draw - 157:draw - 1]]
            assert len(window) == 156
            focus = joint(window)
            assert len(set(focus)) == 15 and [n + 1 for n in focus] == ref["top15"]["joint"]
            label_order = prior["trend"]["label_order"](focus)
            seed = 0x145B2 + draw * 1_000_003
            assert seed == ref["poolSeed"]
            pools = {}
            for case, weight in zip(CASES, WEIGHTS):
                pool, _ = engine["make_pool"]([weight] * 15 + [1.] * 30, seed)
                assert len(pool) == SIZE
                pools[case] = pool
            winning_slots = old["permuted_positions"](label_order, [n - 1 for n in draws[draw - 1][:6]])
            null_rng = random.Random(seed ^ 0x7135AB)
            null_slots = [null_rng.sample(range(45), 6) for _ in range(REPLICATES)]
            counts, null_counts = {}, {}
            for case, pool in pools.items():
                planes = old["ticket_planes"](pool)
                counts[case] = old["exact_fifth"](planes, winning_slots)
                assert counts[case] == old["direct_count"](pool, winning_slots)
                num_hits = 0
                total_exact_fifth = 0
                for i, slots in enumerate(null_slots):
                    count = old["exact_fifth"](planes, slots)
                    hit = count >= 400
                    null_hits[case][i] += hit
                    num_hits += hit
                    total_exact_fifth += count
                null_counts[case] = {"replicatesAtLeast400": num_hits, "mean": total_exact_fifth / REPLICATES}
            assert counts[REFERENCE_CASE] == ref["exactFifth"]["joint"]
            row = {"draw": draw, "historyThrough": draw - 1, "top15": [n + 1 for n in focus],
                   "poolSeed": seed, "exactFifth": counts, "matchedNull": null_counts}
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
    full, first, last = (summaries(part) for part in (rows, rows[:125], rows[125:]))
    assert all(full[REFERENCE_CASE][k] == previous_summary["full"]["joint"][k] for k in full[REFERENCE_CASE])
    null = {}
    for case in CASES:
        counts = null_hits[case]
        avg = sum(counts) / REPLICATES
        observed = full[case]["atLeast400"]
        p = (1 + sum(n >= observed for n in counts)) / (1 + REPLICATES)
        null[case] = {"meanHitRounds": avg, "observedMinusMean": observed - avg,
                      "central95NullRange": [old["quantile"](counts, .025), old["quantile"](counts, .975)],
                      "oneSidedP": p, "adjustedForFive": min(1, p * len(CASES))}
    assert null[REFERENCE_CASE]["meanHitRounds"] == previous_summary["matchedRandomFocus400"]["mean"]
    early_winner = rank(first)[0]
    save(output / "summary.json", {
        "status": "complete", "drawCount": len(rows), "rawGamesPerCase": len(rows) * SIZE,
        "ranking": rank(full), "full": full, "first125": first, "last125": last, "first125Winner": early_winner,
        "pairedVs3Full": {c: prior["paired400"](rows, c, REFERENCE_CASE) for c in CASES if c != REFERENCE_CASE},
        "earlyWinnerVs3InLater125": prior["paired400"](rows[125:], early_winner, REFERENCE_CASE),
        "matchedNullByWeight": null, "roundsSha256": sha(output / "rounds.jsonl"),
    })


if __name__ == "__main__":
    output = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    output.mkdir()
    print(output, flush=True)
    try:
        experiment(output)
    except BaseException:
        save(output / "failure.json", {"status": "incomplete", "cause": traceback.format_exc()})
        raise
