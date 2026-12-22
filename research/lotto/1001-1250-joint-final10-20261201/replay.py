"""Select the first ten diversified games from each previously graded 12,000-game pool."""

import json
import os
import random
import runpy
import subprocess
import sys
import tempfile
import traceback
import zipfile
from bisect import bisect_right
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from itertools import accumulate
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
RAW = ROOT.parent / "1001-1250-joint-weights-20261201"
RAW_RUN = RAW / "run-20261201T125044Z-02d19ab0"
ENGINE_DIR = ROOT.parent / "1001-1250-swap-first5-20261201"
ENGINE_RUN = ENGINE_DIR / "run-20261201T115252Z-413d4653"
trial = runpy.run_path(str(RAW / "replay.py"))
engine, sha, save = trial["engine"], trial["sha"], trial["save"]
sys.path.insert(0, str(ENGINE_DIR))
bridge = runpy.run_path(str(ENGINE_DIR / "replay.py"))
FIRST, LAST, SIZE = trial["FIRST"], trial["LAST"], trial["SIZE"]
CASES = trial["CASES"]


def ordered_pool(case, seed, labels):
    # Same inverse-CDF draws and rejection decisions as make_pool; retain first appearance for score ties.
    weights = [float(case)] * 15 + [1.] * 30
    cumulative = list(accumulate(weights))
    total = cumulative[-1]
    bits = [1 << n for n in labels]
    rng = random.Random(seed)
    games = {}
    while len(games) < SIZE:
        mask = 0
        while mask.bit_count() < 6:
            index = bisect_right(cumulative, rng.random() * total, hi=44)
            mask |= bits[index]
        games[mask] = None
    return games


def jvm(tmp, output):
    archive = ENGINE_RUN / "implementation.zip"
    plan = json.loads((ENGINE_RUN / "plan.json").read_bytes())
    assert sha(archive) == plan["implementationZipSha256"]
    with zipfile.ZipFile(archive) as z:
        runtime = json.loads(z.read("runtime.json"))
        for name in ("current.jar", "support.jar", "Selection.class"):
            (tmp / name).write_bytes(z.read(name))
        for name in ("LottoNumberGenerator.kt", "MiddleFrequencyGapComparison.kt", "LotteryPrizeDiagnostics.kt"):
            current = ROOT.parents[2] / "app/src/main/java/com/habittracker/data/lotto" / name
            assert current.read_bytes() == z.read("app-source/" + name)
    android = Path(os.getenv("ANDROID_HOME") or Path.home() / "Library/Android/sdk") / "platforms/android-35/android.jar"
    assert sha(android) == runtime["androidJarSha256"]
    for studio in sorted(Path("/Applications").glob("Android Studio*.app/Contents")):
        stdlib = studio / "plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar"
        jdk = studio / "jbr/Contents/Home/bin"
        if (jdk / "javac").is_file() and stdlib.is_file() and sha(stdlib) == runtime["stdlibSha256"]:
            break
    else:
        raise RuntimeError("Cannot find the archived Kotlin runtime and local JDK")
    cls = ROOT.parents[2] / "app/build/tmp/kotlin-classes/debug"
    cp = os.pathsep.join(map(str, (tmp, tmp / "current.jar", tmp / "support.jar", stdlib, android, cls)))
    subprocess.run([jdk / "javac", "-proc:none", "-cp", cp, "-d", tmp, ROOT / "FinalTen.java"], check=True)
    with zipfile.ZipFile(output / "bridge.zip", "x", zipfile.ZIP_DEFLATED) as z:
        for path in [Path(__file__), ROOT / "FinalTen.java", *tmp.glob("FinalTen*.class")]:
            z.write(path, path.name)
    return [jdk / "java", "-Xmx768m", "-cp", cp]


def start_ten(stack, java, first, last, cases_per_draw):
    process = bridge["start"](stack, [*java, "FinalTen", str(engine["SOURCE"]), str(first), str(last), str(cases_per_draw)])
    if process.stdout.readline().strip() != "READY":
        raise RuntimeError("The final-ten selector did not become ready")
    return process


def choose(process, draw, case, masks):
    bridge["send"](process, f"{draw} {case}\n" + " ".join(map(str, masks)) + "\n")
    cells = process.stdout.readline().split()
    if cells[:2] != [str(draw), case] or len(cells) != 12:
        raise RuntimeError(f"Unexpected result for {draw} weight {case}: {cells[:2]}")
    games = list(map(int, cells[2:]))
    assert len(set(games)) == 10 and all(game in masks for game in games)
    return games


def verify_ten_fixture(java):
    draw = 1239
    path = engine["SOURCE"].parent / f"round-{draw}.json"
    expected = json.loads(path.read_bytes())["stages"]["frequency.DIVERSIFIED.neutral.full.first20"]["orderedMasks"]
    with ExitStack() as stack:
        source = bridge["start"](stack, [*java, "Selection", str(engine["SOURCE"]), str(draw), str(draw)])
        assert bridge["integers"](source) == [draw]
        pool = bridge["integers"](source)
        assert len(pool) == SIZE
        bridge["send"](source, " ".join(map(str, pool)) + "\n")
        assert bridge["integers"](source)[1:6] == expected[:5] and source.wait() == 0
        fixture = start_ten(stack, java, draw, draw, 1)
        assert choose(fixture, draw, "3.00", pool) == expected[:10] and fixture.wait() == 0


def replay(output, tmp):
    raw_plan, raw_summary, raw_prizes = [json.loads((RAW_RUN / name).read_bytes()) for name in ("plan.json","summary.json","prizes.json")]
    assert raw_summary["roundsSha256"] == sha(RAW_RUN / "rounds.jsonl") == raw_prizes["referenceRoundsSha256"]
    assert raw_plan["inputSha256"] == sha(engine["SOURCE"]) and raw_plan["sourceSha256"] == sha(RAW / "replay.py")
    refs = [json.loads(line) for line in (RAW_RUN / "rounds.jsonl").read_bytes().splitlines()]
    assert [r["draw"] for r in refs] == list(range(FIRST, LAST + 1))
    outcomes = engine["load_draws"]()
    java = jvm(tmp, output)
    save(output / "plan.json", {
        "scope": "retrospective design", "roundsExcludedFromIndependentFinalInclusive": [FIRST, LAST],
        "rawCases": CASES, "rawRun": RAW_RUN.name, "rawRoundsSha256": raw_summary["roundsSha256"],
        "rawPrizeFileSha256": sha(RAW_RUN / "prizes.json"), "drawsSha256": raw_plan["inputSha256"],
        "bridgeSha256": sha(output / "bridge.zip"), "engineArchiveSha256": sha(ENGINE_RUN / "implementation.zip"),
        "rawOrder": "first appearance in the original scenario RNG stream; prior raw results stored unordered pools",
        "finalSelection": "archived direct-issue diversified precise strategy; neutral number evidence, historical middle-gap, stable descending score, selectByOverlap 20 then take first 10",
        "historicalSettings": "empty pattern model and reservations, prior 32, no actual device issuance or purchase data",
    })
    verify_ten_fixture(java)
    print("Archived ten-game fixture matched.", flush=True)
    counts = {case: Counter() for case in CASES}
    hits = {case: [] for case in CASES}
    jackpot_check = None
    with ExitStack() as stack:
        selector = start_ten(stack, java, FIRST, LAST, len(CASES))
        log = stack.enter_context((output / "rounds.jsonl").open("x"))
        for ref, original in zip(refs, raw_prizes["byRound"], strict=True):
            draw = ref["draw"]
            assert original["draw"] == draw and ref["historyThrough"] == draw - 1
            labels = trial["prior"]["trend"]["label_order"]([n - 1 for n in ref["top15"]])
            selected, pools = {}, {}
            for case in CASES:
                pool = ordered_pool(case, ref["poolSeed"], labels)
                selected[case] = choose(selector, draw, case, pool)
                pools[case] = pool
            actual = outcomes[draw - 1]
            assert actual == original["winningMain"] + [original["bonus"]]
            winning, bonus = set(actual[:6]), actual[6]
            row = {"draw": draw, "winningMain": actual[:6], "bonus": bonus, "cases": {}}
            for case in CASES:
                assert engine["grade"](pools[case], actual) == original["cases"][case]["counts"]
                tickets, grades = [], []
                for position, mask in enumerate(selected[case], start=1):
                    numbers = [i + 1 for i in range(45) if mask & (1 << i)]
                    matches = len(winning.intersection(numbers))
                    grade = (2 if bonus in numbers else 3) if matches == 5 else {6:1, 4:4, 3:5}.get(matches, 0)
                    if grade:
                        hits[case].append({"draw":draw, "position":position, "numbers":numbers, "grade":grade})
                    tickets.append(numbers)
                    grades.append(grade)
                batch_counts = Counter(grades)
                main_mask = sum(1 << (n - 1) for n in winning)
                exact = Counter((mask & main_mask).bit_count() for mask in selected[case])
                second = sum((mask & main_mask).bit_count() == 5 and bool(mask & (1 << (bonus - 1)))
                             for mask in selected[case])
                assert [batch_counts[i] for i in range(6)] == [
                    exact[0] + exact[1] + exact[2], exact[6], second, exact[5] - second, exact[4], exact[3]]
                counts[case].update(grades)
                row["cases"][case] = {"games":tickets, "grades":grades}
                if draw == 1176 and case == "2.75":
                    assert original["cases"][case]["counts"][1] == 1
                    jackpot_check = {"round":draw, "weight":case, "numbers":sorted(winning),
                                      "selected": 1 in grades, "position": grades.index(1) + 1 if 1 in grades else None}
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            if (draw - FIRST + 1) % 50 == 0:
                print(f"{draw - FIRST + 1}/{len(refs)}", flush=True)
        assert selector.wait() == 0
    summary = {}
    for case in CASES:
        assert sum(counts[case].values()) == 10 * len(refs)
        best = min((h["grade"] for h in hits[case]), default=None)
        summary[case] = {"bestGrade": best, "counts": [counts[case][i] for i in range(6)],
                         "bestHits":[h for h in hits[case] if h["grade"] == best]}
    assert jackpot_check is not None
    save(output / "summary.json", {"status":"complete", "rounds":len(refs), "gamesPerCase":10 * len(refs),
        "countsIndex":"0=no prize, 1..5=exact grade", "cases":summary, "rawJackpotTracking":jackpot_check,
        "roundsSha256":sha(output / "rounds.jsonl")})


if __name__ == "__main__":
    out = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    out.mkdir()
    print(out, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-final10-") as tmp:
            replay(out, Path(tmp))
    except BaseException:
        save(out / "failure.json", {"cause":traceback.format_exc(), "status":"incomplete"})
        raise
