"""Paired retrospective test of rising-frequency vs smoothed-frequency and blind top-15s."""

from collections import Counter
from datetime import datetime, timezone
from math import comb
from pathlib import Path
from uuid import uuid4
import json
import os
import platform
import random
import runpy
import sys
import traceback


ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT.parent / "1001-1250-fifth-concentration-20261201"
REFERENCE = ORIGINAL / "run-20261201T121933Z-67de30ab"
sys.path.insert(0, str(ORIGINAL))
old = runpy.run_path(str(ORIGINAL / "replay.py"))
engine = old["shared"]
BALLS = tuple(range(45))
FIRST, LAST, SIZE = 1001, 1250, 12000
ARMS = ("rising", "frequency", "blind")
sha, save = old["sha"], old["save"]


def rising_group(prior):
    def counts(draws):
        return Counter(n - 1 for balls in draws for n in balls[:6])
    recent, preceding = counts(prior[-16:]), counts(prior[-52:-16])
    score = [9 * recent[b] - 4 * preceding[b] for b in BALLS]
    rank = sorted(BALLS, key=lambda b: (-score[b], b))
    return rank[:15], score, score[rank[14]] == score[rank[15]]


def label_order(focus):
    return sorted(focus) + sorted(set(BALLS) - set(focus))


def paired(rows, reference):
    signs = [int(r["exactFifth"]["rising"] >= 400) - int(r["exactFifth"][reference] >= 400) for r in rows]
    wins, losses = signs.count(1), signs.count(-1)
    n = len(signs)
    rng = random.Random(20261201)
    deltas = sorted(100 * sum(rng.choices(signs, k=n)) / n for _ in range(10_000))
    discordant = wins + losses
    return {"risingOnly": wins, "referenceOnly": losses, "ties": n - discordant, "deltaPp": 100 * (wins - losses) / n,
            "exploratoryPairedBootstrap95Pp": [deltas[249], deltas[9749]],
            "oneSidedPairedSignP": sum(comb(discordant, j) for j in range(wins, discordant + 1)) / (2 ** discordant)}


def main(output):
    old_plan = json.loads((REFERENCE / "plan.json").read_bytes())
    ref_summary = json.loads((REFERENCE / "summary.json").read_bytes())
    assert sha(engine["SOURCE"]) == old_plan["inputSha256"]
    assert sha(REFERENCE / "rounds.jsonl") == ref_summary["roundsSha256"]
    for path, expected in old_plan["fileHashes"].items():
        assert sha(ROOT.parent / path) == expected
    source = engine["load_draws"]()
    saved = [json.loads(line) for line in (REFERENCE / "rounds.jsonl").read_bytes().splitlines()]
    assert [r["draw"] for r in saved] == list(range(FIRST, LAST + 1))
    save(output / "plan.json", {
        "scope": "retrospective exploratory evaluation of previously inspected draws",
        "excludedFromIndependentFinalInclusive": [FIRST, LAST], "python": platform.python_version(),
        "comparison": list(ARMS), "inputSha256": old_plan["inputSha256"],
        "referencePlanSha256": sha(REFERENCE / "plan.json"), "referenceSummarySha256": sha(REFERENCE / "summary.json"),
        "sourceSha256": sha(Path(__file__)), "referenceSourceHashes": old_plan["fileHashes"],
        "focus": "T-16..T-1 main-ball rate minus T-52..T-17 main-ball rate, ties ascending ball; take top 15",
        "exactIntegerRanking": "9 * recent16Count - 4 * preceding36Count; divide by 144 for rate difference",
        "pool": "12000 unique anonymous games per round, selected 15 slots weight 3, rest weight 1; common pool and original relabeling/seed policy for all arms",
        "seedPolicy": old_plan["seed"], "primary": "draws with >=400 exact-fifth games",
        "secondary": ">=500, <200, mean, counts with >=3 and >=4 winning main balls among focused 15",
        "uncertainty": "paired whole-draw bootstrap 10000 replicates with seed 20261201; descriptive only",
        "priorMatchedNull": "reuse saved 1024-sequence null mean and interval, invariant to scored labels on identical anonymous pool; do not reuse p-value for old observed statistic",
    })
    rows = []
    with (output / "rounds.jsonl").open("x") as log:
        for reference in saved:
            draw = reference["draw"]
            prior = source[:draw - 1]
            group, score, cutoff_tie = rising_group(prior)
            rates = engine["rates_before"](prior)
            baseline = sorted(BALLS, key=lambda b: (-rates[b], b))[:15]
            seed = 0x145B2 + draw * 1_000_003
            blind_order = list(BALLS)
            random.Random(seed ^ 0x624901).shuffle(blind_order)
            assert seed == reference["poolSeed"] and [b + 1 for b in baseline] == reference["top15"]
            assert [b + 1 for b in blind_order[:15]] == reference["blindGroup"]
            orders = {"rising": label_order(group), "frequency": label_order(baseline), "blind": blind_order}
            pool, attempts = engine["make_pool"](old["SLOT_WEIGHTS"], seed)
            assert len(pool) == SIZE and attempts == reference["generationAttempts"]
            planes = old["ticket_planes"](pool)
            winning = [n - 1 for n in source[draw - 1][:6]]
            counts, hits = {}, {}
            for arm, order in orders.items():
                positions = old["permuted_positions"](order, winning)
                counts[arm] = old["exact_fifth"](planes, positions)
                hits[arm] = sum(p < 15 for p in positions)
            assert counts["rising"] == old["direct_count"](pool, old["permuted_positions"](orders["rising"], winning))
            assert counts["frequency"] == reference["exactFifth"]["scoreFocus"] and counts["blind"] == reference["exactFifth"]["blindFocus"]
            row = {"draw": draw, "historyThrough": draw - 1, "rising15": [n + 1 for n in group],
                   "integerScoreByNumber": score, "tieAtCutoff": cutoff_tie,
                   "focusMainHits": hits, "exactFifth": counts}
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
    arms = {}
    for arm in ARMS:
        hits = [r["focusMainHits"][arm] for r in rows]
        arms[arm] = {**old["stats"]([r["exactFifth"][arm] for r in rows]),
                     "focusHitsMean": sum(hits) / len(hits), "atLeast3MainInFocus": sum(h >= 3 for h in hits),
                     "atLeast4MainInFocus": sum(h >= 4 for h in hits)}
    def null_result(key):
        result = ref_summary[key]
        return {k: result[k] for k in ("expectedHitDraws", "central95NullRangeOfHitDraws")}
    save(output / "summary.json", {
        "status": "complete", "rounds": len(rows), "poolSize": SIZE, "arms": arms,
        "paired400": {arm: paired(rows, arm) for arm in ("frequency", "blind")},
        "tieAtCutoffRounds": sum(r["tieAtCutoff"] for r in rows), "matchedNullSequences": ref_summary["matchedNullReplicates"],
        "randomFocus400": null_result("randomFocus400"), "randomFocus500": null_result("randomFocus500"),
        "risingTop15Signal": old["signal_test"](sum(r["focusMainHits"]["rising"] for r in rows), len(rows)),
        "roundsSha256": sha(output / "rounds.jsonl"),
    })


if __name__ == "__main__":
    output = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    output.mkdir()
    print(output, flush=True)
    try:
        main(output)
    except BaseException:
        save(output / "failure.json", {"status": "incomplete", "cause": traceback.format_exc()})
        raise
