"""Compare five new batch selectors with recorded selections from identical raw pools."""

import json
import math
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
PREVIOUS = ROOT.parent / "1001-1250-compression-20261201"
REF = PREVIOUS / "run-20261201T130904Z-e62cc03d"
previous = runpy.run_path(str(PREVIOUS / "replay.py"))
original, raw, engine = (previous[k] for k in ("original", "RAW_RUN", "engine"))
sha, save = previous["sha"], previous["save"]
weights = previous["CASES"]
methods = ("analogue", "paircover", "marginal", "consensus", "shape")
controls = ("native", "representatives", "random")


def read(path):
    return json.loads(path.read_bytes())


def read_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def mask(numbers):
    return sum(1 << (n - 1) for n in numbers)


def numbers(game):
    return [n for n in range(1, 46) if game & (1 << (n - 1))]


def has_prize(grades, cap):
    return any(0 < g <= cap for g in grades)


def paired_stats(a, b):
    wins = sum(x and not y for x, y in zip(a, b, strict=True))
    losses = sum(y and not x for x, y in zip(a, b, strict=True))
    n = wins + losses
    exact = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n)
    return {"onlyMethod": wins, "onlyControl": losses, "ppDifference": (wins-losses)*100/len(a),
            "exactTwoSidedMcNemar": exact, "bonferroni15": min(1.0, 15 * exact)}


def wilson(success, size):
    z = 1.959963984540054
    p = success / size
    denominator = 1 + z*z/size
    centre = (p + z*z/(2*size)) / denominator
    half_width = z * math.sqrt(p*(1-p)/size + z*z/(4*size*size)) / denominator
    return [max(0, centre-half_width), min(1, centre+half_width)]


def describe(rows, weight):
    result = {}
    for name in (*methods, *controls):
        selected = [r["cases"][weight][name] for r in rows]
        grades = [x["grades"] for x in selected]
        counts = Counter(g for batch in grades for g in batch)
        assert sum(counts.values()) == 2500
        hits = [has_prize(batch, 3) for batch in grades]
        top = [{"draw": row["draw"], "slot": i, "grade": grade, "numbers": numbers(game)}
               for row, batch in zip(rows, selected, strict=True)
               for i, (game, grade) in enumerate(zip(batch["games"], batch["grades"], strict=True), 1)
               if 0 < grade <= 3]
        result[name] = {
            "exactGrades1Through5": [counts[i] for i in range(1, 6)],
            "bestGrade": min((g for g in counts if g), default=None),
            "hitRoundsAtLeast3rd4th5th": [sum(has_prize(batch, cap) for batch in grades) for cap in (3, 4, 5)],
            "thirdOrBetterRoundRateWilson95": wilson(sum(hits), len(hits)),
            "thirdOrBetterByHalf": [sum(hits[:125]), sum(hits[125:])], "topHits": top,
        }
        if name in methods:
            result[name]["pairedThirdOrBetter"] = {
                c: paired_stats(hits, [has_prize(r["cases"][weight][c]["grades"], 3) for r in rows])
                for c in controls}
    return result


def run(out, tmp):
    prior_plan, prior_summary = read(REF/"plan.json"), read(REF/"summary.json")
    assert sha(REF/"rounds.jsonl") == prior_summary["roundsSha256"]
    assert sha(raw/"rounds.jsonl") == prior_plan["rawRecordsSha256"]
    assert sha(raw/"prizes.json") == prior_plan["prizesSha256"]
    assert sha(engine["SOURCE"]) == prior_plan["inputSha256"]
    refs, baselines = read_rows(raw/"rounds.jsonl"), read_rows(REF/"rounds.jsonl")
    prizes = read(raw/"prizes.json")["byRound"]
    outcomes = engine["load_draws"]()
    sources = [Path(__file__), *(ROOT/name for name in ("choose.cpp", "scenario.hpp", "structural.hpp", "shape.hpp"))]
    exe = tmp / "choose"
    subprocess.run(["clang++", "-O3", "-std=c++17", ROOT/"choose.cpp", "-o", exe], check=True)
    with zipfile.ZipFile(out/"source.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for path in sources:
            archive.write(path, path.name)
    save(out/"plan.json", {
        "design": "retrospective, inspected draws 1001..1250 excluded from independent final evaluation",
        "draws": [1001, 1250], "rawSize": 12000, "finalSize": 10,
        "primaryWeight": "3.00 (previous final-ten candidate)", "sensitivityWeights": [w for w in weights if w != "3.00"],
        "primary": "number of draws retaining at least one 3rd-or-better game; ties stay tied",
        "secondary": "exact prize counts; number of draws with at least one 4th-or-better or any prize",
        "controls": controls, "methods": methods, "tieBreak": "oldest original pool slot on exact ties",
        "selectors": "see source.zip; only ascending previous 156 main draw masks and 12000 raw tickets supplied",
        "selection": "retain every prespecified arm; no pooling results across weights or methods",
        "uncertainty": "round-based Wilson 95% intervals; exact paired McNemar, 5 new methods x 3 controls at primary weight; sensitivity descriptive",
        "rawSeed": "0x145B2 + draw * 1000003; identical ordered candidate pools to previous run",
        "historicalSettings": "archived simulation, native controls use empty pattern/reservation history",
        "oldRecordsSha256": prior_summary["roundsSha256"], "priorPlanSha256": sha(REF/"plan.json"),
        "rawRecordsSha256": prior_plan["rawRecordsSha256"], "rawPrizesSha256": prior_plan["prizesSha256"],
        "drawsSha256": prior_plan["inputSha256"], "sourceZipSha256": sha(out/"source.zip"),
        "generationSourceSha256": sha(previous["TEN"]/"replay.py"), "toolSha256": sha(exe)})
    rows = []
    with ExitStack() as stack:
        proc = original["bridge"]["start"](stack, [exe])
        log = stack.enter_context((out/"rounds.jsonl").open("x"))
        for ref, baseline, prize in zip(refs, baselines, prizes, strict=True):
            draw = ref["draw"]
            assert draw == baseline["draw"] == prize["draw"] == 1001 + len(rows)
            assert ref["historyThrough"] == draw-1 and ref["poolSeed"] == 0x145B2 + draw*1000003
            history = [mask(n[:6]) for n in outcomes[draw-157:draw-1]]
            assert len(history) == 156
            labels = original["trial"]["prior"]["trend"]["label_order"]([x-1 for x in ref["top15"]])
            groups, raw_pools = {}, {}
            for w in weights:
                pool = original["ordered_pool"](w, ref["poolSeed"], labels)
                tickets = list(pool)
                assert len(tickets) == 12000
                wid = int(w.replace(".", ""))
                original["bridge"]["send"](proc, f"{draw} {wid}\n" + " ".join(map(str, history))
                                            + "\n" + " ".join(map(str, tickets)) + "\n")
                response = list(map(int, proc.stdout.readline().split()))
                if len(response) != 52 or response[:2] != [draw, wid]:
                    raise RuntimeError(f"missing selections at {draw}/{w}")
                chosen = {}
                for i, name in enumerate(methods):
                    slots = response[2+10*i:12+10*i]
                    assert len(set(slots)) == 10 and all(0 <= s < len(tickets) for s in slots)
                    chosen[name] = [tickets[s] for s in slots]
                for c in controls:
                    chosen[c] = baseline["cases"][w][c]["games"]
                    assert len(set(chosen[c])) == 10 and all(g in pool for g in chosen[c])
                groups[w], raw_pools[w] = chosen, pool
            actual = outcomes[draw-1]
            assert actual == prize["winningMain"]+[prize["bonus"]]
            main, bonus = mask(actual[:6]), mask(actual[6:])
            row = {"draw": draw, "historyThrough": draw-1, "cases": {}}
            for w, chosen in groups.items():
                assert engine["grade"](raw_pools[w], actual) == prize["cases"][w]["counts"]
                result = {}
                for name, games in chosen.items():
                    grades = previous["grade"](games, main, bonus)
                    if name in controls:
                        assert grades == baseline["cases"][w][name]["grades"]
                    for game, grade in zip(games, grades, strict=True):
                        matches = len(set(numbers(game)).intersection(actual[:6]))
                        check = (2 if actual[6] in numbers(game) else 3) if matches == 5 else {6:1, 4:4, 3:5}.get(matches, 0)
                        assert grade == check
                        if 0 < grade <= 3:
                            assert any(hit["numbers"] == numbers(game) and hit["grade"] == grade
                                       for hit in prize["cases"][w]["topThreeTickets"])
                    result[name] = {"games": games, "grades": grades}
                row["cases"][w] = result
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(rows) == 250 and rows[-1]["draw"] == 1250
    summary = {w: describe(rows, w) for w in weights}
    for w in weights:
        for c in controls:
            assert summary[w][c]["exactGrades1Through5"] == prior_summary["byWeight"][w]["methods"][c]["exactGradeCounts"][1:]
    jackpot_row = rows[1176-1001]["cases"]["2.75"]
    save(out/"summary.json", {"status": "complete", "distinctDraws": len(rows), "gamesPerMethodAndWeight": 2500,
                              "primaryWeight": "3.00", "byWeight": summary,
                              "raw3plusHitRoundsByWeight": {w: prior_summary["byWeight"][w]["roundsWithRawThirdOrBetter"] for w in weights},
                              "jackpot1176BestAt275": {m: min((g for g in batch["grades"] if g), default=None)
                                                       for m, batch in jackpot_row.items()},
                              "roundsSha256": sha(out/"rounds.jsonl")})


if __name__ == "__main__":
    dest = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    dest.mkdir()
    print(dest, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-alternatives-") as work:
            run(dest, Path(work))
    except BaseException:
        save(dest/"failure.json", {"status": "incomplete", "error": traceback.format_exc()})
        raise
