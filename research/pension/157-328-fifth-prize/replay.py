"""Replay five research policies using the app's existing JVM classes and score frozen selections."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from analyze import analyze


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    previous = here.parent / "157-328-suffix-scope"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=here)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    names = ["selections.tsv", "appeared-stages.tsv.gz", "results.json"]
    if any((output / name).exists() for name in names):
        parser.error("결과 파일이 이미 있습니다. 다른 출력 폴더를 지정해 주세요.")
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    modules = Path.home() / ".gradle/caches/modules-2/files-2.1"
    kotlin = next((modules / "org.jetbrains.kotlin/kotlin-stdlib/2.2.0").glob("*/kotlin-stdlib-2.2.0.jar"))
    classes = root / "app/build/tmp/kotlin-classes/debug"
    pkg = Path("com/habittracker")
    src = root / "app/src/main/java" / pkg
    draws = src / "data/lotto/PensionLotterySeedData.kt"
    drivers = [previous / "SuffixReplay.java", here / "SuffixThreeReplay.java", here / "SuffixRankAlternatives.java"]
    inputs = [here / "plan.json", here / "analyze.py", here / "replay.py", draws, previous / "rounds.tsv", *drivers,
              src / "ui/lotto/PensionLotteryGeneratorViewModel.kt", src / "ui/lotto/PensionLotteryViewModel.kt",
              src / "data/lotto/PensionShortlistComparison.kt",
              classes / pkg / "ui/lotto/PensionLotteryGeneratorViewModelKt.class",
              classes / pkg / "ui/lotto/PensionLotteryViewModelKt.class",
              classes / pkg / "data/lotto/PensionShortlistComparison.class"]
    evidence = {str(p.relative_to(root)): sha256(p) for p in inputs}
    with tempfile.TemporaryDirectory(prefix="pension-fifth-") as directory:
        work = Path(directory)
        json_sources = []
        for source in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
            # The desktop JVM needs the SDK implementation without Android-only annotations.
            body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", source.read_text())
            body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
            target = work / source.name
            target.write_text(body)
            json_sources.append(target)
        if len(json_sources) != 6:
            raise RuntimeError("Android SDK 32 JSON 소스 6개가 필요합니다.")
        cp = os.pathsep.join(map(str, (work, classes, kotlin, sdk / "platforms/android-35/android.jar")))
        subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *json_sources, *drivers], check=True)
        selections = work / "selections.tsv"
        stages = work / "appeared-stages.tsv"
        subprocess.run([jdk / "bin/java", "-Xmx600m", "-cp", cp, "com.habittracker.ui.lotto.SuffixThreeReplay",
                        draws, selections, stages], check=True)
        with (output / names[0]).open("xb") as stream:
            stream.write(selections.read_bytes())
        with (output / names[1]).open("xb") as stream:
            stream.write(gzip.compress(stages.read_bytes(), mtime=0))
        outcomes = {int(r): n for r, n in re.findall(r"(?m)^\s*(\d+),[1-5],(\d{6})\s*$", draws.read_text())}
        report = analyze(output / names[0], stages, outcomes, previous / "rounds.tsv")
        report["input_sha256"] = evidence
        report["output_sha256"] = {name: sha256(output / name) for name in names[:2]}
        report["java"] = subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0]
        with (output / names[2]).open("x") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        for count, result in report["counts"].items():
            print(count, {arm: (v["completed"], v["observed_hits"], v["fair_mean_probability_percent"])
                          for arm, v in result["arms"].items()})


if __name__ == "__main__":
    main()
