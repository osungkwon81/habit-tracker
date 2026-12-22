"""Paired first-five historical replay with the archived Android Kotlin domain binaries."""

import hashlib
import heapq
import json
import os
import platform
import random
import runpy
import subprocess
import tempfile
import traceback
import zipfile
from contextlib import ExitStack
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
from uuid import uuid4

from metrics import assess, summarize


ROOT = Path(__file__).resolve().parent
ARCHIVED = ROOT.parent / "1239-1250-design-20261130"
ARCHIVE = ARCHIVED / "implementation.zip"
DRAWS = ARCHIVED / "draws.tsv"
PRIOR = ROOT.parent / "1001-raw-pool-coverage-20261201"
FIRST, LAST, SIZE, TOTAL = 1001, 1250, 12_000, 8_145_060
BITS = tuple(1 << n for n in range(45))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_new(path, data):
    with path.open("x") as out:
        json.dump(data, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")


def build_tools(tmp, output):
    android = Path(os.getenv("ANDROID_HOME") or Path.home() / "Library/Android/sdk") / "platforms/android-35/android.jar"
    with zipfile.ZipFile(ARCHIVE) as z:
        runtime = json.loads(z.read("runtime.json"))
        assert digest(android.read_bytes()) == runtime["android.jar"]
        for name in ("replay.jar", "support.jar"):
            (tmp / name).write_bytes(z.read(name))
    for studio in sorted(Path("/Applications").glob("Android Studio*.app/Contents")):
        stdlib = studio / "plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar"
        java_bin = studio / "jbr/Contents/Home/bin"
        if (java_bin / "javac").is_file() and stdlib.is_file() and digest(stdlib.read_bytes()) == runtime["kotlin-stdlib.jar"]:
            break
    else:
        raise RuntimeError("Missing archived Kotlin runtime or compatible local JDK")
    domain = ROOT.parents[2] / "app/src/main/java/com/habittracker/data/lotto"
    sources = [domain / name for name in ("LottoNumberGenerator.kt", "LotteryPrizeDiagnostics.kt", "LottoRoundPortfolio.kt",
                                          "LottoDesignRecordJson.kt", "MiddleFrequencyGapComparison.kt")]
    classes = ROOT.parents[2] / "app/build/tmp/kotlin-classes/debug"
    compiler = studio / "plugins/Kotlin/kotlinc/bin/kotlinc"
    compile_path = os.pathsep.join(map(str, (classes, android)))
    subprocess.run([compiler, "-jvm-target", "17", "-module-name", "lottery_replay", f"-Xfriend-paths={classes}",
                    "-classpath", compile_path, *sources, "-d", tmp / "current.jar"], check=True,
                   env={**os.environ, "JAVA_HOME": str(java_bin.parent)})
    classpath = os.pathsep.join(map(str, (tmp, tmp / "current.jar", tmp / "support.jar", stdlib, android, classes)))
    subprocess.run([java_bin / "javac", "-proc:none", "-cp", classpath, "-d", tmp,
                    ROOT / "Selection.java", ROOT / "Balanced.java"], check=True)
    subprocess.run(["clang++", "-std=c++17", "-O3", ROOT / "swap.cpp", "-o", tmp / "swap"], check=True)
    with zipfile.ZipFile(output / "implementation.zip", "x", zipfile.ZIP_DEFLATED) as evidence:
        for name in ("replay.py", "metrics.py", "swap.cpp", "Selection.java", "Balanced.java"):
            evidence.write(ROOT / name, name)
        for source in [*sources, domain / "UpperPrizeComparison.kt", domain / "LotteryPatternEvolution.kt"]:
            evidence.write(source, "app-source/" + source.name)
        for artifact in [tmp / "swap", tmp / "current.jar", tmp / "support.jar", *tmp.glob("*.class")]:
            evidence.write(artifact, artifact.name)
        evidence.writestr("runtime.json", json.dumps({
            "archivedKotlinBundleSha256": digest(ARCHIVE.read_bytes()), "stdlibSha256": runtime["kotlin-stdlib.jar"],
            "androidJarSha256": runtime["android.jar"], "python": platform.python_version(),
            "java": subprocess.check_output([java_bin / "java", "-version"], stderr=subprocess.STDOUT, text=True).strip(),
            "clang": subprocess.check_output(["clang++", "--version"], text=True).splitlines()[0]}))
    return [java_bin / "java", "-Xmx640m", "-cp", classpath]


def integers(process):
    line = process.stdout.readline()
    if not line:
        raise RuntimeError(f"Premature EOF from {process.args[0]} (status {process.poll()})")
    return list(map(int, line.split()))


def send(process, data):
    process.stdin.write(data)
    process.stdin.flush()


def start(stack, command):
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    def stop():
        if process.poll() is None:
            process.kill()
        process.wait()
        process.stdin.close()
        process.stdout.close()
    stack.callback(stop)
    return process


def swapped(process, draw, native):
    seed = 0x145B2 + draw * 1_000_003
    assert len(native) == len(set(native)) == SIZE
    # Prior coverage replay shuffled slots of the mask-sorted input. Keep the native slots for ranking ties.
    slots = sorted(range(SIZE), key=native.__getitem__)
    random.Random(seed ^ 0x5A17).shuffle(slots)
    proposal_rng = random.Random(seed ^ 0x3D89)
    packet = [str(draw), " ".join(map(str, native))]
    for slot in slots:
        # At unit weights the six smallest U's are the same as the six smallest -log(1-U)'s.
        keys = [proposal_rng.random() for _ in BITS]
        proposal = sum(BITS[i] for i in heapq.nsmallest(6, range(45), key=keys.__getitem__))
        packet.append(f"{slot} {proposal}")
    send(process, "\n".join(packet) + "\n")
    r, before, after, accepted, dup = integers(process)
    changed = integers(process)
    assert r == draw and len(changed) == len(set(changed)) == SIZE and after >= before
    assert sum(a != b for a, b in zip(native, changed)) == accepted
    return changed, {"baseline3PlusCovered": before, "candidate3PlusCovered": after,
                     "accepted": accepted, "duplicatesSkipped": dup}


def verify_fixture(swap, java, tmp):
    prior = runpy.run_path(str(PRIOR / "replay.py"))
    plan = json.loads((PRIOR / "plan.json").read_bytes())
    old = json.loads((PRIOR / "summary.json").read_bytes())["swapFromCommonLinear"]["uniform"]
    pool = sorted(prior["previous"]["make_pool"](plan["rates"], plan["initialSeedAllArms"])[0])
    changed, info = swapped(swap, FIRST, pool)
    assert info["candidate3PlusCovered"] == old["covered"] and prior["mask_digest"](changed) == old["poolSha256"]
    # Validate both app classifiers against an archived ordered first-five before entering the long loop.
    smoke_round = 1239
    stages = json.loads((ARCHIVED / f"round-{smoke_round}.json").read_bytes())["stages"]
    with ExitStack() as checks:
        command = [str(DRAWS), str(smoke_round), str(smoke_round)]
        d = start(checks, [*java, "Selection", *command])
        b = start(checks, [*java, "Balanced", *command])
        assert integers(d) == [smoke_round]
        base = integers(d)
        send(d, " ".join(map(str, base)) + "\n")
        picks, bpicks = integers(d), integers(b)
        assert picks[1:6] == picks[6:] == stages["frequency.DIVERSIFIED.neutral.full.first5"]["orderedMasks"]
        assert bpicks[1:6] == stages["uniform.BALANCED.standard.top.first5"]["orderedMasks"]
        assert d.wait() == b.wait() == 0


def round_assessment(output, draw, outcome):
    assert len(output) == 11 and output[0] == draw
    before, after = output[1:6], output[6:]
    return {kind: {"games": games, **assess(games, outcome)} for kind, games in (("baseline", before), ("candidate", after))}


def record_run(output, tmp):
    java = build_tools(tmp, output)
    fixture_stages = {"diversified": "frequency.DIVERSIFIED.neutral.full.first5", "balanced": "uniform.BALANCED.standard.top.first5"}
    write_new(output / "plan.json", {
        "purpose": "retrospective design, first five direct recommendations, no actual purchases",
        "roundsExcludedFromIndependentFinalInclusive": [FIRST, LAST], "targetDrawDataUsedOnlyInAssessment": True,
        "inputSha256": digest(DRAWS.read_bytes()), "implementationZipSha256": digest((output / "implementation.zip").read_bytes()),
        "archivedBundleSha256": digest(ARCHIVE.read_bytes()), "poolSizeBeforeAndAfter": SIZE, "gamesPerArmPerRound": 5,
        "model": "default empty pattern model, prior 32, historical middle-gap adjustment, no pre-reserved combos",
        "seed": "0x145B2 + round * 1000003; swap order xor 0x5A17, uniform proposals xor 0x3D89; balanced bands xor 0x53545241",
        "diversified": "native Kotlin frequency pool, unchanged vs 12000 unit-weight proposals, accept strict radius-one union gains; rank all and direct-issue first five of twenty on both",
        "balanced": "native uniform pool, unchanged standard score. Top 260 vs four rank bands of 3000, Kotlin shuffle and draw 65 per band, restore rank order; same direct-issue selector in both",
        "primary": "number of rounds with one or more 4th-or-better games among first five",
        "secondary": "third/fifth-or-better counts and hit rounds; exact five-game coverage for third/fourth-or-better",
        "referenceStages": fixture_stages, "historicalSettings": "not a replay of device-local historical model, purchase, seed or exclusions",
    })
    rows = []
    with ExitStack() as stack:
        swap = start(stack, [tmp / "swap"])
        verify_fixture(swap, java, tmp)
        print("Verified native first-five fixtures and previous raw-pool swap digest.", flush=True)
        args = [str(DRAWS), str(FIRST), str(LAST)]
        diversified = start(stack, [*java, "Selection", *args])
        balanced = start(stack, [*java, "Balanced", *args])
        outcomes = stack.enter_context(DRAWS.open())
        for _ in islice(outcomes, FIRST - 1):
            pass
        log = stack.enter_context((output / "rounds.jsonl").open("x"))
        for draw in range(FIRST, LAST + 1):
            assert integers(diversified) == [draw]
            base = integers(diversified)
            after, raw = swapped(swap, draw, base)
            send(diversified, " ".join(map(str, after)) + "\n")
            d, b = integers(diversified), integers(balanced)
            assert set(d[1:6]) <= set(base) and set(d[6:]) <= set(after)
            if draw >= 1239:
                stages = json.loads((ARCHIVED / f"round-{draw}.json").read_bytes())["stages"]
                assert digest(json.dumps(base, separators=(",", ":")).encode()) == stages["frequency.raw"]["orderedGamesSha256"]
                for key, picks in (("diversified", d), ("balanced", b)):
                    assert picks[1:6] == stages[fixture_stages[key]]["orderedMasks"], (key, draw)
            target, *balls = map(int, next(outcomes).split())
            assert target == draw
            row = {"draw": draw, "raw": raw, "winningMainAndBonus": balls, "diversified": round_assessment(d, draw, balls),
                   "balanced": round_assessment(b, draw, balls)}
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            os.fsync(log.fileno())
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"{len(rows)}/{LAST-FIRST+1} rounds", flush=True)
        swap.stdin.close()
        for p in (balanced, diversified, swap):
            assert p.wait() == 0
    summary = summarize(rows)
    summary["rawMean3PlusProbabilityPct"] = {
        arm: sum(r["raw"][f"{arm}3PlusCovered"] for r in rows) * 100 / (TOTAL * len(rows))
        for arm in ("baseline", "candidate")}
    summary["rawImprovedRounds"] = sum(r["raw"]["candidate3PlusCovered"] > r["raw"]["baseline3PlusCovered"] for r in rows)
    summary["status"] = "complete"
    summary["archiveBaselineFixtureRoundsPerStrategy"] = 12
    summary["roundsSha256"] = digest((output / "rounds.jsonl").read_bytes())
    write_new(output / "summary.json", summary)


if __name__ == "__main__":
    output = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    output.mkdir()
    print(output, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-first5-") as temp:
            record_run(output, Path(temp))
    except BaseException:
        write_new(output / "failure.json", {"status": "incomplete", "error": traceback.format_exc()})
        raise
