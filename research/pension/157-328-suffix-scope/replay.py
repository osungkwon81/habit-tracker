"""Run the paired desktop experiment against existing app classes. No Android build or install."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


here = Path(__file__).resolve().parent
root = here.parents[2]
output = Path(sys.argv[1]) if len(sys.argv) == 2 else here
classes = root / "app/build/tmp/kotlin-classes/debug"
src = root / "app/src/main/java/com/habittracker"
draws = src / "data/lotto/PensionLotterySeedData.kt"
sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
stdlib = next((Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0").glob("*/kotlin-stdlib-2.2.0.jar"))
output.mkdir(parents=True, exist_ok=True)
if any((output / name).exists() for name in ("rounds.tsv", "results.json")):
    raise SystemExit("기존 결과가 있습니다. 다른 출력 디렉터리를 지정해 주세요.")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory(prefix="pension-suffix-") as tmp:
    work = Path(tmp)
    json_sources = []
    for source in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
        # Keep Android's JSON implementation, removing platform-only annotation dependencies for the JVM.
        body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", source.read_text())
        body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
        target = work / source.name
        target.write_text(body)
        json_sources.append(target)
    if len(json_sources) != 6:
        raise RuntimeError("Android SDK 32 JSON 소스 6개가 필요합니다.")
    cp = os.pathsep.join(map(str, (work, classes, stdlib, sdk / "platforms/android-35/android.jar")))
    subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *json_sources, here / "SuffixReplay.java"], check=True)
    table = work / "rounds.tsv"
    subprocess.run([jdk / "bin/java", "-Xmx600m", "-cp", cp, "com.habittracker.ui.lotto.SuffixReplay", draws, table], check=True)
    with table.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    by_key = {(int(r["round"]), int(r["count"]), r["arm"]): r for r in rows}
    rounds = range(157, 329)
    if len(rows) != len(by_key) or len(rows) != len(rounds) * 6:
        raise ValueError("회차·규모·방식 누락 또는 중복")
    summary = {}
    for count in (5, 10):
        paired = [r for r in rounds if not any(by_key[r, count, a]["failure"] for a in ("recent3", "all"))]
        metrics = {}
        for arm in ("recent3", "all", "uniform"):
            data = [by_key[r, count, arm] for r in paired]
            for row in data:
                numbers = row["numbers"].split(",")
                endings = {n[-2:] for n in numbers}
                if (len(set(numbers)) != count or any(not re.fullmatch(r"\d{6}", n) for n in numbers)
                        or len(endings) != int(row["distinct_suffixes"])
                        or int(row["hit"]) != int(row["winning_number"][-2:] in endings)):
                    raise ValueError(f"집계 불일치 {row}")
            metrics[arm] = {
                "failures_all_rounds": sum(bool(by_key[r, count, arm]["failure"]) for r in rounds),
                "mean_exact_probability_percent_paired": sum(int(row["distinct_suffixes"]) for row in data) / len(data) if data else None,
                "observed_hits_paired": sum(int(row["hit"]) for row in data),
                "fallbacks_all_rounds": sum(int(by_key[r, count, arm]["fallbacks"]) for r in rounds),
            }
        def diff(r, field):
            return int(by_key[r, count, "all"][field]) - int(by_key[r, count, "recent3"][field])
        summary[count] = {"attempted": len(rounds), "paired": len(paired), "arms": metrics,
                          "more_suffixes": sum(diff(r, "distinct_suffixes") > 0 for r in paired),
                          "fewer_suffixes": sum(diff(r, "distinct_suffixes") < 0 for r in paired),
                          "all_only_hits": [r for r in paired if diff(r, "hit") > 0],
                          "recent3_only_hits": [r for r in paired if diff(r, "hit") < 0]}
    files = [here / name for name in ("plan.json", "SuffixReplay.java", "replay.py")] + [
        draws, src / "ui/lotto/PensionLotteryGeneratorViewModel.kt", src / "data/lotto/PensionShortlistComparison.kt",
        classes / "com/habittracker/ui/lotto/PensionLotteryGeneratorViewModelKt.class",
        classes / "com/habittracker/ui/lotto/PensionLotteryViewModelKt.class",
        classes / "com/habittracker/data/lotto/PensionShortlistComparison.class"]
    result = {"summary": summary, "sha256": {str(p.relative_to(root)): digest(p) for p in files},
              "rounds_sha256": digest(table), "java": subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0]}
    with (output / "rounds.tsv").open("xb") as f:
        f.write(table.read_bytes())
    with (output / "results.json").open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
