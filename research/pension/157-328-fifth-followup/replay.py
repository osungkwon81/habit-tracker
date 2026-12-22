"""Generate and freeze all ten comparisons before evaluating ordinary prize matches."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from analysis import analyze


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(output):
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    previous = here.parent / "157-328-fifth-prize"
    selections = output / "selections.tsv"
    results = output / "results.json"
    output.mkdir(parents=True, exist_ok=True)
    if selections.exists() or results.exists():
        raise FileExistsError("새 출력 디렉터리를 지정해 주세요.")
    classes = root / "app/build/tmp/kotlin-classes/debug"
    pkg = Path("com/habittracker")
    source = root / "app/src/main/java" / pkg
    draws = source / "data/lotto/PensionLotterySeedData.kt"
    stdlib_cache = Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0"
    stdlib = next(stdlib_cache.glob("*/kotlin-stdlib-2.2.0.jar"))
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    drivers = [here.parent / "157-328-suffix-scope/SuffixReplay.java", here / "DiverseMethods.java", here / "FollowupReplay.java"]
    prior_picks = previous / "selections.tsv"
    prior_results = previous / "results.json"
    prior = json.loads(prior_results.read_text())
    if digest(prior_picks) != prior["output_sha256"]["selections.tsv"] or digest(draws) != prior["input_sha256"][str(draws.relative_to(root))]:
        raise ValueError("기준 실험의 번호나 회차 이력 해시가 달라졌습니다.")
    files = [here / name for name in ("plan.json", "analysis.py", "replay.py")] + [
        *drivers, prior_picks, prior_results, draws, source / "ui/lotto/PensionLotteryGeneratorViewModel.kt",
        source / "ui/lotto/PensionLotteryViewModel.kt", source / "data/lotto/PensionShortlistComparison.kt",
        classes / pkg / "ui/lotto/PensionLotteryGeneratorViewModelKt.class",
        classes / pkg / "ui/lotto/PensionLotteryViewModelKt.class", classes / pkg / "data/lotto/PensionShortlistComparison.class"]
    evidence = {str(p.relative_to(root)): digest(p) for p in files}
    with tempfile.TemporaryDirectory(prefix="pension-fifth-followup-") as tmp:
        work = Path(tmp)
        json_sources = []
        for source_file in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
            # Preserve the Android JSON implementation while omitting Android-only annotations on desktop.
            body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", source_file.read_text())
            body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
            copy = work / source_file.name
            copy.write_text(body)
            json_sources.append(copy)
        if len(json_sources) != 6:
            raise RuntimeError("Android SDK 32 JSON 소스 6개가 필요합니다.")
        cp = os.pathsep.join(map(str, (work, classes, stdlib, sdk / "platforms/android-35/android.jar")))
        subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *json_sources, *drivers], check=True)
        trial = work / "selections.tsv"
        subprocess.run([jdk / "bin/java", "-Xmx600m", "-cp", cp,
                        "com.habittracker.ui.lotto.FollowupReplay", draws, trial], check=True)
        with selections.open("xb") as f:
            f.write(trial.read_bytes())
    outcomes = {int(r): n for r, n in re.findall(r"(?m)^\s*(\d+),[1-5],(\d{6})\s*$", draws.read_text())}
    report = analyze(selections, outcomes, prior_picks, prior_results)
    report["input_sha256"] = evidence
    report["output_sha256"] = {"selections.tsv": digest(selections)}
    report["java"] = subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0]
    with results.open("x") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    for count, group in report["counts"].items():
        print(count, {arm: (metrics["completed"], metrics["observed_hits"]) for arm, metrics in group["arms"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    run(parser.parse_args().output.resolve())
