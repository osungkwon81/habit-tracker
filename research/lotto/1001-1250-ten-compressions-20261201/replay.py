"""Ten prespecified ten-ticket compression rules, replayed against the same original pools."""

import json
import os
import runpy
import subprocess
import tempfile
import traceback
import zipfile
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "1001-1250-compression-alternatives-20261201"
REF = PREVIOUS / "run-20261201T131708Z-9b8703ab"
base = runpy.run_path(str(PREVIOUS / "replay.py"))
original, raw, engine, weights = (base[k] for k in ("original", "raw", "engine", "weights"))
sha, save, read, read_rows = (base[k] for k in ("sha", "save", "read", "read_rows"))
mask, numbers, has_prize = (base[k] for k in ("mask", "numbers", "has_prize"))
METHODS = ("transition", "renewal", "successor", "determinant", "maximinRank",
           "wheel", "motif", "latent", "walkforward", "latin")
CONTROLS = ("native", "representatives", "analogue", "random")
PRIMARY = "3.00"


def summarize(rows, weight, raw_hit_rounds):
    groups = [r["cases"][weight] for r in rows]
    rates = {name: [has_prize(g[name]["grades"], 3) for g in groups] for name in (*METHODS, *CONTROLS)}
    summary = {}
    for name, top_rounds in rates.items():
        batches = [group[name] for group in groups]
        counts = Counter(g for batch in batches for g in batch["grades"])
        assert sum(counts.values()) == 2500
        upper = [{"draw": row["draw"], "position": slot, "numbers": numbers(game), "grade": g}
                 for row, batch in zip(rows, batches, strict=True)
                 for slot, (game, g) in enumerate(zip(batch["games"], batch["grades"], strict=True), 1)
                 if 0 < g <= 3]
        hits = sum(top_rounds)
        result = {"exactGrades1To5": [counts[i] for i in range(1, 6)],
                  "best": min((g for g in counts if g), default=None),
                  "roundsWithThirdOrBetter": hits, "rawEligibleRounds": raw_hit_rounds,
                  "hitRoundRateWilson95": base["wilson"](hits, len(rows)),
                  "conditionalRetentionRate": hits / raw_hit_rounds,
                  "thirdOrBetterHitRoundsFirstLast125": [sum(top_rounds[:125]), sum(top_rounds[125:])],
                  "roundsWithFourthOrBetter": sum(has_prize(b["grades"], 4) for b in batches),
                  "roundsWithAnyPrize": sum(has_prize(b["grades"], 5) for b in batches),
                  "topTickets": upper}
        if name in METHODS and weight == PRIMARY:
            pairs = {}
            for control in CONTROLS:
                p = base["paired_stats"](top_rounds, rates[control])
                del p["bonferroni15"]
                p["adjustedFor40"] = min(1., len(METHODS) * len(CONTROLS) * p["exactTwoSidedMcNemar"])
                pairs[control] = p
            result["pairedWithControls"] = pairs
        summary[name] = result
    return summary


def select(process, draw, weight, history, pool):
    wid = int(weight.replace(".", ""))
    original["bridge"]["send"](process, f"{draw} {wid}\n" + " ".join(map(str, history))
                               + "\n" + " ".join(map(str, pool)) + "\n")
    reply = list(map(int, process.stdout.readline().split()))
    if len(reply) != 2 + 10 * len(METHODS) or reply[:2] != [draw, wid]:
        raise RuntimeError(f"missing essential selections at draw {draw}, weight {weight}")
    selected = {}
    for i, name in enumerate(METHODS):
        slots = reply[2+10*i:12+10*i]
        assert len(set(slots)) == 10 and all(0 <= slot < len(pool) for slot in slots)
        selected[name] = [pool[slot] for slot in slots]
    return selected


def run(out, tmp):
    prior_plan, prior_summary = read(REF/"plan.json"), read(REF/"summary.json")
    assert sha(REF/"rounds.jsonl") == prior_summary["roundsSha256"]
    assert sha(raw/"rounds.jsonl") == prior_plan["rawRecordsSha256"]
    assert sha(raw/"prizes.json") == prior_plan["rawPrizesSha256"]
    assert sha(engine["SOURCE"]) == prior_plan["drawsSha256"]
    refs, baselines = read_rows(raw/"rounds.jsonl"), read_rows(REF/"rounds.jsonl")
    prizes = read(raw/"prizes.json")["byRound"]
    draw_history = engine["load_draws"]()
    assert len(refs) == len(baselines) == len(prizes) == 250
    exe = tmp/"choose"
    files = [Path(__file__), *(ROOT/x for x in ("choose.cpp","temporal.hpp","geometry.hpp","statmodels.hpp"))]
    subprocess.run(["clang++", "-std=c++17", "-O3", ROOT/"choose.cpp", "-o", exe], check=True)
    with zipfile.ZipFile(out/"source.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for f in files:
            archive.write(f, f.name)
    save(out/"plan.json", {
        "scope": "retrospective exploration; 1001..1250 repeatedly inspected; exclude from independent final",
        "historicPrefix": "T-1; each selector receives latest 156 completed main-number masks in chronological order and original ordered pool",
        "drawsInclusive": [1001,1250], "pool": 12000, "final": 10, "primaryWeight": PRIMARY,
        "sensitivityWeights": [w for w in weights if w != PRIMARY],
        "primaryMetric": "draws where at least one 3rd-or-better survives into 10; ties remain tied",
        "secondary": "raw-hit-conditional retention, exact grades, fourth-or-better rounds, any-prize rounds, two 125-draw segments",
        "inference": "one unit per draw; Wilson 95% for any upper hit; exact paired McNemar, 10 selectors x 4 controls at primary weight only",
        "cases": METHODS, "controls": CONTROLS, "definitionsAndTies": "full code in source.zip",
        "inputSha256": prior_plan["drawsSha256"], "rawPrizesSha256": prior_plan["rawPrizesSha256"],
        "rawRowsSha256": prior_plan["rawRecordsSha256"], "recordedControlRowsSha256": prior_summary["roundsSha256"],
        "recordedControlPlanSha256": sha(REF/"plan.json"), "helperSourceSha256": sha(PREVIOUS/"replay.py"),
        "poolGenerationSourceSha256": prior_plan["generationSourceSha256"], "exeSha256": sha(exe),
        "sourceArchiveSha256": sha(out/"source.zip"), "nativeControl": prior_plan["historicalSettings"],
        "rawSeed": prior_plan["rawSeed"], "usingOutcomeToSelect": False})
    rows = []
    raw_eligible = Counter()
    with ExitStack() as stack:
        process = original["bridge"]["start"](stack, [exe])
        log = stack.enter_context((out/"rounds.jsonl").open("x"))
        for ref, baseline, prize in zip(refs, baselines, prizes, strict=True):
            draw = ref["draw"]
            assert draw == 1001 + len(rows) == baseline["draw"] == prize["draw"]
            assert baseline["historyThrough"] == ref["historyThrough"] == draw - 1
            assert ref["poolSeed"] == 0x145B2 + draw*1000003
            history = [mask(b[:6]) for b in draw_history[draw-157:draw-1]]
            assert len(history) == 156
            labels = original["trial"]["prior"]["trend"]["label_order"]([n-1 for n in ref["top15"]])
            pools, groups = {}, {}
            for w in weights:
                pool = original["ordered_pool"](w, ref["poolSeed"], labels)
                assert len(pool) == 12000
                group = select(process, draw, w, history, list(pool))
                for c in CONTROLS:
                    group[c] = baseline["cases"][w][c]["games"]
                assert all(len(set(batch)) == 10 and all(g in pool for g in batch) for batch in group.values())
                pools[w], groups[w] = pool, group
            actual = draw_history[draw-1]
            assert actual == prize["winningMain"] + [prize["bonus"]]
            main, bonus = mask(actual[:6]), mask(actual[6:])
            row = {"draw": draw, "historyThrough": draw-1, "cases": {}}
            for w, group in groups.items():
                raw_counts = prize["cases"][w]["counts"]
                assert engine["grade"](pools[w], actual) == raw_counts
                raw_eligible[w] += int(sum(raw_counts[1:4]) > 0)
                winners = {(hit["grade"], tuple(hit["numbers"])) for hit in prize["cases"][w]["topThreeTickets"]}
                row["cases"][w] = {}
                for name, games in group.items():
                    grades = base["previous"]["grade"](games, main, bonus)
                    for g, game in zip(grades, games, strict=True):
                        nums = set(numbers(game))
                        hits = len(nums.intersection(actual[:6]))
                        check = (2 if actual[6] in nums else 3) if hits == 5 else {6:1,4:4,3:5}.get(hits, 0)
                        assert check == g
                        if 0 < g <= 3:
                            assert (g, tuple(sorted(nums))) in winners
                    if name in CONTROLS:
                        assert grades == baseline["cases"][w][name]["grades"]
                    row["cases"][w][name] = {"games": games, "grades": grades}
            rows.append(row)
            log.write(json.dumps(row, separators=(",",":"))+"\n")
            log.flush()
            os.fsync(log.fileno())
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
        process.stdin.close()
        assert process.wait() == 0
    assert rows[-1]["draw"] == 1250 and dict(raw_eligible) == prior_summary["raw3plusHitRoundsByWeight"]
    by_weight = {w: summarize(rows, w, raw_eligible[w]) for w in weights}
    for w in weights:
        for c in CONTROLS:
            assert by_weight[w][c]["exactGrades1To5"] == prior_summary["byWeight"][w][c]["exactGrades1Through5"]
    jackpot = rows[1176-1001]["cases"]["2.75"]
    save(out/"summary.json", {"status": "complete", "independentDrawCount": len(rows), "primaryWeight": PRIMARY,
         "gamesPerMethodPerWeight": 2500, "newMethods": METHODS, "controls": CONTROLS, "byWeight": by_weight,
         "jackpot1176At275FinalBest": {m: min((g for g in batch["grades"] if g), default=None) for m,batch in jackpot.items()},
         "roundsSha256": sha(out/"rounds.jsonl")})


if __name__ == "__main__":
    out = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    out.mkdir()
    print(out, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-ten-") as tmp:
            run(out, Path(tmp))
    except BaseException:
        save(out/"failure.json", {"status": "incomplete", "traceback": traceback.format_exc()})
        raise
