"""Compare ten-game compressions of fixed prior-only historical raw pools."""

import json
import math
import os
import platform
import random
import runpy
import subprocess
import tempfile
import traceback
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
TEN = ROOT.parent / "1001-1250-joint-final10-20261201"
TEN_RUN = TEN / "run-20261201T130044Z-4de7b823"
original = runpy.run_path(str(TEN / "replay.py"))
trial, engine, sha, save = (original[k] for k in ("trial", "engine", "sha", "save"))
RAW_RUN = original["RAW_RUN"]
CASES = trial["CASES"]
METHODS = ("native", "representatives", "composition", "random")
N, G = 12_000, 10
BITS = tuple(1 << i for i in range(45))


def coverage(games, pool):
    all_outcomes = set(games)
    for game in games:
        outside = [b for b in BITS if not game & b]
        inside = [b for b in BITS if game & b]
        for drop in inside:
            five = game ^ drop
            all_outcomes.update(five | add for add in outside)
    return sum(m in pool for m in all_outcomes), len(all_outcomes)


def sampling_controls(pool, focus, seed):
    games = list(pool)
    bins = [(game & focus).bit_count() for game in games]
    freq = Counter(bins)
    quotas = [G * freq[k] // N for k in range(7)]
    remainder_order = sorted(range(7), key=lambda k: (-(G * freq[k] % N), k))
    for k in remainder_order[:G - sum(quotas)]:
        quotas[k] += 1
    order = list(range(N))
    random.Random(seed ^ 0xC04D71).shuffle(order)
    stratified = []
    for i in order:
        k = bins[i]
        if quotas[k]:
            quotas[k] -= 1
            stratified.append(games[i])
            if len(stratified) == G:
                break
    assert not any(quotas)
    return stratified, [games[i] for i in order[:G]]


def grade(games, main, bonus):
    result = []
    for game in games:
        hits = (game & main).bit_count()
        result.append((2 if game & bonus else 3) if hits == 5 else {6: 1, 4: 4, 3: 5}.get(hits, 0))
    return result


def summarize(rows, case):
    data = [r["cases"][case] for r in rows]
    totals = {}
    for name in METHODS:
        grades = [r[name]["grades"] for r in data]
        counts = Counter(g for batch in grades for g in batch)
        upper = sum(counts[g] for g in (1, 2, 3))
        totals[name] = {
            "exactGradeCounts": [counts[g] for g in range(6)], "highestGrade": min(g for g in counts if g),
            "thirdOrBetterGames": upper, "thirdOrBetterHitRounds": sum(any(0 < g <= 3 for g in batch) for batch in grades),
            "fourthOrBetterHitRounds": sum(any(0 < g <= 4 for g in batch) for batch in grades),
            "meanRawTargetsWithinOneBall": sum(r[name]["rawCovered"] for r in data) / len(data),
            "meanUnrestrictedThirdOrBetterOutcomes": sum(r[name]["allCovered"] for r in data) / len(data),
            "fullThirdOrBetterCoverageDraws": sum(r[name]["allCovered"] == 235 * G for r in data),
        }
    raw_hits = [r["rawThirdOrBetterGames"] for r in data]
    return {"methods": totals, "rawThirdOrBetterGames": sum(raw_hits),
            "roundsWithRawThirdOrBetter": sum(n > 0 for n in raw_hits),
            "expectedRandomRetentionGames": G * sum(raw_hits) / N,
            "expectedRandomRetentionHitRounds": sum(1 - math.comb(N - h, G) / math.comb(N, G) for h in raw_hits)}


def run(out, tmp):
    raw_file = RAW_RUN / "rounds.jsonl"
    final_file = TEN_RUN / "rounds.jsonl"
    prizes_file = RAW_RUN / "prizes.json"
    raw_summary = json.loads((RAW_RUN / "summary.json").read_bytes())
    final_plan = json.loads((TEN_RUN / "plan.json").read_bytes())
    final_summary = json.loads((TEN_RUN / "summary.json").read_bytes())
    assert sha(raw_file) == raw_summary["roundsSha256"] == final_plan["rawRoundsSha256"]
    assert sha(prizes_file) == final_plan["rawPrizeFileSha256"] and sha(final_file) == final_summary["roundsSha256"]
    raw_records = [json.loads(s) for s in raw_file.read_bytes().splitlines()]
    prior_tens = [json.loads(s) for s in final_file.read_bytes().splitlines()]
    upper = json.loads(prizes_file.read_bytes())["byRound"]
    outcomes = engine["load_draws"]()
    exe = tmp / "represent"
    subprocess.run(["clang++", "-std=c++17", "-O3", ROOT / "represent.cpp", "-o", exe], check=True)
    save(out / "plan.json", {
        "purpose": "retrospective exploratory comparison; no independent final evaluation, no app change",
        "drawsExcludedFromIndependentFinalInclusive": [1001, 1250], "weights": CASES, "prespecifiedReferenceWeight": "3.50",
        "inputSha256": sha(engine["SOURCE"]), "rawRecordsSha256": sha(raw_file), "priorTenSha256": sha(final_file),
        "prizesSha256": sha(prizes_file), "toolSha256": sha(exe), "python": platform.python_version(),
        "sources": {p.name: sha(p) for p in (Path(__file__), ROOT / "represent.cpp", TEN / "replay.py")},
        "originalGeneration": "identical prior-only weighted generation in original first-accepted order",
        "representatives": "greedy maximum new raw outcomes matching >=5 balls; earliest original slot wins ties",
        "composition": "allocate 10 slots proportional to raw counts of games containing 0..6 focus numbers via largest remainders; ties by lower count; common seeded permutation",
        "random": "first ten from pool permutation seeded by original pool seed xor 0xC04D71",
        "primary": "actual third-or-better prize retained in final ten, against original native selections; summarize separately by weight",
        "secondary": "4th/5th prizes, exact number of raw targets and all possible targets within one substitution of the ten games",
        "jackpot": "retrospective audit only; never supplied as input to any selection",
    })
    rows = []
    with ExitStack() as stack:
        helper = original["bridge"]["start"](stack, [exe])
        log = stack.enter_context((out / "rounds.jsonl").open("x"))
        for ref, old_ten, old_prizes in zip(raw_records, prior_tens, upper, strict=True):
            draw = ref["draw"]
            assert draw == old_ten["draw"] == old_prizes["draw"] and ref["historyThrough"] == draw - 1
            focus_balls = [n - 1 for n in ref["top15"]]
            focus_mask = sum(BITS[n] for n in focus_balls)
            labels = trial["prior"]["trend"]["label_order"](focus_balls)
            selections = {}
            for case in CASES:
                pool = original["ordered_pool"](case, ref["poolSeed"], labels)
                original["bridge"]["send"](helper, f"{draw} {case}\n" + " ".join(map(str, pool)) + "\n")
                reply = helper.stdout.readline().split()
                if len(reply) != G + 3 or reply[:2] != [str(draw), case]:
                    raise RuntimeError(f"Incomplete response for draw {draw} weight {case}")
                reps = list(map(int, reply[2:-1]))
                stratified, random_games = sampling_controls(pool, focus_mask, ref["poolSeed"])
                native = [sum(BITS[n-1] for n in game) for game in old_ten["cases"][case]["games"]]
                chosen = dict(zip(METHODS, (native, reps, stratified, random_games)))
                checks = {}
                for method, games in chosen.items():
                    assert len(set(games)) == len(games) == G and all(g in pool for g in games)
                    checks[method] = coverage(games, pool)
                assert checks["representatives"][0] == int(reply[-1])
                selections[case] = (chosen, checks)
            actual = outcomes[draw-1]
            assert actual == old_ten["winningMain"] + [old_ten["bonus"]]
            main, bonus = sum(BITS[n-1] for n in actual[:6]), BITS[actual[6]-1]
            row = {"draw": draw, "cases": {}}
            for case, (chosen, checks) in selections.items():
                raw_counts = old_prizes["cases"][case]["counts"]
                group = {"rawThirdOrBetterGames": sum(raw_counts[1:4])}
                for method, games in chosen.items():
                    grades = grade(games, main, bonus)
                    group[method] = {"games": games, "grades": grades,
                                     "rawCovered": checks[method][0], "allCovered": checks[method][1]}
                    if method == "native":
                        assert old_ten["cases"][case]["grades"] == grades
                    if min((g for g in grades if g), default=6) <= 3:
                        witnesses = {(x["grade"], tuple(x["numbers"])) for x in old_prizes["cases"][case]["topThreeTickets"]}
                        for game, g in zip(games, grades):
                            if 0 < g <= 3:
                                assert (g, tuple(i+1 for i in range(45) if game & BITS[i])) in witnesses
                row["cases"][case] = group
            rows.append(row)
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/250", flush=True)
        helper.stdin.close()
        assert helper.wait() == 0
    assert [r["draw"] for r in rows] == list(range(1001, 1251))
    jackpot = next(r for r in rows if r["draw"] == 1176)["cases"]["2.75"]
    save(out / "summary.json", {"status": "complete", "draws": len(rows), "finalGamesPerWeightPerMethod": G * len(rows),
         "byWeight": {case: summarize(rows, case) for case in CASES},
         "jackpot1176FinalBest": {m: min((g for g in jackpot[m]["grades"] if g), default=None) for m in METHODS},
         "roundsSha256": sha(out / "rounds.jsonl")})


if __name__ == "__main__":
    out = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    out.mkdir()
    print(out, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-compress-") as tmp:
            run(out, Path(tmp))
    except BaseException:
        save(out / "failure.json", {"status": "incomplete", "error": traceback.format_exc()})
        raise
