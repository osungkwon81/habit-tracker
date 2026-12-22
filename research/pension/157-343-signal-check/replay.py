"""Freeze five next-draw distributions and practical selections, then score the two time windows."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

from models import NAMES, forecasts
from score import score


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_history(seed, extension, last):
    history = {}
    for r, g, n in re.findall(r"(?m)^\s*(\d+),([1-5]),(\d{6})\s*$", seed.read_text()):
        if int(r) in history:
            raise ValueError("앱 내장 회차 중복")
        history[int(r)] = (int(g), n)
    if set(history) != set(range(1, 329)):
        raise ValueError("기준 이력 1~328회 불일치")
    if last > 328:
        with extension.open(newline="", encoding="utf-8") as f:
            records = csv.DictReader(f, delimiter="\t")
            if records.fieldnames != ["round", "group", "number"]:
                raise ValueError("추가 이력 형식 오류")
            for row in records:
                r, g, n = int(row["round"]), int(row["group"]), row["number"]
                if r in history or not 329 <= r <= 343 or not 1 <= g <= 5 or not re.fullmatch(r"[0-9]{6}", n):
                    raise ValueError(f"추가 이력 오류 {r}")
                history[r] = (g, n)
    if any(r not in history for r in range(1, last + 1)):
        raise ValueError("구간 내 회차 누락")
    return {r: history[r] for r in range(1, last + 1)}


def freeze_predictions(history, path):
    block = struct.Struct(">1000d")
    past_numbers = [history[r][1] for r in range(1, 157)]
    with path.open("xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as out:
        for r in range(157, len(history) + 1):
            probabilities = forecasts(past_numbers)
            out.write(struct.pack(">i", r))
            for name in NAMES:
                out.write(block.pack(*probabilities[name]))
            past_numbers.append(history[r][1])


def replay(output, last):
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    output.mkdir(parents=True, exist_ok=True)
    artifact_names = ("probabilities.gz", "selections.tsv", "scores.tsv", "results.json")
    if any((output / name).exists() for name in artifact_names):
        raise FileExistsError("기존 실험을 보존하려면 새 결과 폴더를 사용해 주세요.")
    pkg = Path("com/habittracker")
    source = root / "app/src/main/java" / pkg
    classes = root / "app/build/tmp/kotlin-classes/debug"
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    stdlib_cache = Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0"
    stdlib = next(stdlib_cache.glob("*/kotlin-stdlib-2.2.0.jar"))
    seed = source / "data/lotto/PensionLotterySeedData.kt"
    extension = here / "additional-draws.tsv"
    history = read_history(seed, extension, last)
    prior = here.parent / "157-328-fifth-prize/selections.tsv"
    proof = json.loads(prior.with_name("results.json").read_text())
    if digest(prior) != proof["output_sha256"]["selections.tsv"] or digest(seed) != proof["input_sha256"][str(seed.relative_to(root))]:
        raise ValueError("기준 이력 또는 이전 추천 파일 불일치")
    drivers = [here.parent / "157-328-suffix-scope/SuffixReplay.java",
               here.parent / "157-328-fifth-followup/DiverseMethods.java", here / "SignalReplay.java"]
    inputs = [here / name for name in ("plan.json", "models.py", "score.py", "replay.py")] + [
        *drivers, seed, prior, source / "ui/lotto/PensionLotteryGeneratorViewModel.kt",
        classes / pkg / "ui/lotto/PensionLotteryGeneratorViewModelKt.class",
        classes / pkg / "ui/lotto/PensionLotteryViewModelKt.class", classes / pkg / "data/lotto/PensionShortlistComparison.class"]
    if last > 328:
        inputs.extend([extension, here / "additional-draws-source.json"])
    input_hashes = {str(path.relative_to(root)): digest(path) for path in inputs}
    with tempfile.TemporaryDirectory(prefix="pension-signal-") as tmp:
        work = Path(tmp)
        json_sources = []
        for source_file in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
            # The desktop JVM uses the SDK JSON implementation without its Android-only annotations.
            body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", source_file.read_text())
            body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
            copy = work / source_file.name
            copy.write_text(body)
            json_sources.append(copy)
        if len(json_sources) != 6:
            raise RuntimeError("Android SDK 32 JSON 소스 6개가 필요합니다.")
        cp = os.pathsep.join(map(str, (work, classes, stdlib, sdk / "platforms/android-35/android.jar")))
        subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *json_sources, *drivers], check=True)
        data = work / "history.tsv"
        with data.open("x") as f:
            f.write("round\tgroup\tnumber\n")
            for r, (g, n) in history.items():
                f.write(f"{r}\t{g}\t{n}\n")
        probs = work / artifact_names[0]
        picks = work / artifact_names[1]
        freeze_predictions(history, probs)
        subprocess.run([jdk / "bin/java", "-Xmx600m", "-cp", cp, "com.habittracker.ui.lotto.SignalReplay",
                        data, probs, picks, str(last)], check=True)
        for path in (probs, picks):
            with path.open("rb") as src, (output / path.name).open("xb") as dst:
                shutil.copyfileobj(src, dst)
    result, rows = score(output / artifact_names[0], output / artifact_names[1],
                         {r: entry[1] for r, entry in history.items()}, last, prior)
    with (output / "scores.tsv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result["input_sha256"] = input_hashes
    result["output_sha256"] = {name: digest(output / name) for name in artifact_names[:-1]}
    result["java"] = subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0]
    with (output / "results.json").open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    for name, segment in result["segments"].items():
        print(name, segment["draws"], {model: round(v["geo_probability_ratio"], 4)
                                       for model, v in segment["forecasts"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    parser.add_argument("--last", type=int, default=343, choices=range(328, 344))
    args = parser.parse_args()
    replay(args.output.resolve(), args.last)
