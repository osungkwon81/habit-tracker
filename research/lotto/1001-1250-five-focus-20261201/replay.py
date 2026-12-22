"""Compare five additional prior-only ways of concentrating a 12,000-game lotto pool."""

import json
import os
import platform
import random
import runpy
import traceback
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from rules import groups


ROOT = Path(__file__).resolve().parent
TREND_DIR = ROOT.parent / "1001-1250-fifth-trend-20261201"
TREND_RUN = TREND_DIR / "run-20261201T122731Z-fff7d2bf"
trend = runpy.run_path(str(TREND_DIR / "replay.py"))
old, engine = trend["old"], trend["engine"]
FIVE = ("consensus", "gap", "successor", "pair", "joint")
SIX = FIVE + ("rising",)
ARMS = SIX + ("frequency", "blind")
FIRST, LAST = 1001, 1250
REPLICATES = old["REPLICATES"]
sha, save = old["sha"], old["save"]


def arm_stats(rows):
    out = {}
    for arm in ARMS:
        hits = [r["mainMatches"][arm] for r in rows]
        out[arm] = {**old["stats"]([r["exactFifth"][arm] for r in rows]),
                    "top15AtLeast3": sum(v >= 3 for v in hits),
                    "top15AtLeast4": sum(v >= 4 for v in hits), "meanTop15Hits": sum(hits) / len(hits)}
    return out


def ranking(stats, choices):
    return sorted(choices, key=lambda arm: (-stats[arm]["atLeast400"], stats[arm]["below200"], choices.index(arm)))


def paired400(rows, arm, reference):
    d = [int(r["exactFifth"][arm] >= 400) - int(r["exactFifth"][reference] >= 400) for r in rows]
    rng = random.Random(20261201)
    samples = sorted(100 * sum(rng.choices(d, k=len(d))) / len(d) for _ in range(10_000))
    return {"armOnly": d.count(1), "referenceOnly": d.count(-1), "deltaPp": 100 * sum(d) / len(d),
            "descriptivePairedBootstrap95Pp": [samples[249], samples[9749]]}


def experiment(output):
    previous_run = trend["REFERENCE"]
    old_rows_path, trend_rows_path = previous_run / "rounds.jsonl", TREND_RUN / "rounds.jsonl"
    previous_summary = json.loads((previous_run / "summary.json").read_bytes())
    trend_summary = json.loads((TREND_RUN / "summary.json").read_bytes())
    assert sha(old_rows_path) == previous_summary["roundsSha256"] and sha(trend_rows_path) == trend_summary["roundsSha256"]
    original_rows = [json.loads(line) for line in old_rows_path.read_bytes().splitlines()]
    trend_rows = [json.loads(line) for line in trend_rows_path.read_bytes().splitlines()]
    assert [r["draw"] for r in original_rows] == [r["draw"] for r in trend_rows] == list(range(FIRST, LAST+1))
    draws = engine["load_draws"]()
    save(output / "plan.json", {
        "purpose": "exploratory on previously examined historical results; no operational change",
        "roundsExcludedFromIndependentFinalInclusive": [FIRST, LAST], "gamesPerPool": 12_000,
        "inputSha256": sha(engine["SOURCE"]), "five": list(FIVE), "existingTrial": "rising",
        "rules": {
            "consensus": "minimize worst frequency rank between last 16 and preceding 156; tie by rank sum then ball ID",
            "gap": "15 longest consecutive absences as of T-1",
            "successor": "find historical draws sharing >=2 main balls with draw T-1 and known successors before T; rank conditional next-ball rate minus overall successor rate",
            "pair": "last 156 draws, greedy addition maximizing summed pair-frequency residuals, starting with most frequent ball",
            "joint": "last 156 draws, greedily maximize jointly covered historical triples then attempt one exchange maximizing historical draws with >=4 in focus",
        },
        "tiesWithinModels": "ascending ball IDs after each method's documented scoring and tie-break steps",
        "pool": "15 slots weight 3 and 30 slots weight 1; one shared pool per draw. Ascending ID within each focus and complement; blind order reproduces prior control",
        "seed": "0x145B2 + draw * 1000003; blind permutation xor 0x624901; null xor 0x7135AB",
        "primary": "number of rounds with >=400 exact-fifth games; tie by fewer below-200 rounds then listed order",
        "secondary": "rounds with >=500 or below 200 exact-fifth games; mean and median; >=3 and >=4 main matches in predicted 15",
        "split": "choose among five and separately among six solely on rounds 1001..1125. Describe later performance on 1126..1250; neither half is a new independent confirmation",
        "null": "1024 paired null sequences, exact-fifth threshold; Monte Carlo upper-tail add-one, Bonferroni over six scored experimental rules for the primary endpoint",
        "references": {str(p.relative_to(ROOT.parent)): sha(p) for p in
                       (old_rows_path, trend_rows_path, TREND_DIR / "replay.py", ROOT / "rules.py", Path(__file__))},
        "python": platform.python_version(),
    })
    simulated = [0] * REPLICATES
    rows = []
    with (output / "rounds.jsonl").open("x") as log:
        for draw, prev, rising in zip(range(FIRST, LAST + 1), original_rows, trend_rows):
            focus = groups(draws[:draw - 1])
            assert tuple(focus) == FIVE and rising["historyThrough"] == prev["historyThrough"] == draw - 1
            focus.update({"rising": [n-1 for n in rising["rising15"]], "frequency": [n-1 for n in prev["top15"]]})
            orders = {arm: trend["label_order"](balls) for arm, balls in focus.items()}
            seed = 0x145B2 + draw * 1_000_003
            blind_order = list(range(45))
            random.Random(seed ^ 0x624901).shuffle(blind_order)
            orders["blind"] = blind_order
            focus["blind"] = blind_order[:15]
            assert all(len(balls) == len(set(balls)) == 15 and set(balls) <= set(range(45)) for balls in focus.values())
            pool, attempts = engine["make_pool"](old["SLOT_WEIGHTS"], seed)
            assert len(pool) == 12000 and attempts == prev["generationAttempts"]
            planes = old["ticket_planes"](pool)
            winning = [n-1 for n in draws[draw-1][:6]]
            counts, hits = {}, {}
            for arm in ARMS:
                positions = old["permuted_positions"](orders[arm], winning)
                counts[arm] = old["exact_fifth"](planes, positions)
                hits[arm] = sum(p < 15 for p in positions)
                if arm in FIVE:
                    assert counts[arm] == old["direct_count"](pool, positions)
                else:
                    assert counts[arm] == rising["exactFifth"][arm] and hits[arm] == rising["focusMainHits"][arm]
            rng = random.Random(seed ^ 0x7135AB)
            n400 = 0
            for i in range(REPLICATES):
                flag = old["exact_fifth"](planes, rng.sample(range(45), 6)) >= 400
                simulated[i] += flag
                n400 += flag
            assert n400 == prev["nullDrawsAtLeast400"]
            row = {"draw": draw, "historyThrough": draw-1, "poolSeed": seed,
                   "top15": {k: [n+1 for n in v] for k, v in focus.items()}, "exactFifth": counts, "mainMatches": hits}
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
    all_stats, design, later = [arm_stats(subset) for subset in (rows, rows[:125], rows[125:])]
    null = {}
    for arm in SIX:
        observed = all_stats[arm]["atLeast400"]
        p = (1 + sum(n >= observed for n in simulated)) / (1 + REPLICATES)
        null[arm] = {"oneSidedP": p, "adjustedForSix": min(1., 6 * p)}
    best = ranking(all_stats, FIVE)[0]
    selected_early = ranking(design, FIVE)[0]
    save(output / "summary.json", {
        "status": "complete", "rounds": len(rows), "full": all_stats, "first125": design, "last125": later,
        "rankingFive": ranking(all_stats, FIVE), "rankingSix": ranking(all_stats, SIX), "preselectedOnFirst125": selected_early,
        "preselectedIncludingRising": ranking(design, SIX)[0],
        "winnerVsFrequencyFull": paired400(rows, best, "frequency"),
        "preselectedVsFrequencyLater": paired400(rows[125:], selected_early, "frequency"),
        "winnerVsBlindFull": paired400(rows, best, "blind"), "matchedRandomFocus400": {
            "replicates": REPLICATES, "mean": sum(simulated) / REPLICATES,
            "range95": [old["quantile"](simulated, .025), old["quantile"](simulated, .975)], "byArm": null},
        "roundsSha256": sha(output / "rounds.jsonl"),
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
