"""Replay the two raw pools through the archived app's shortlist and issue paths."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = HERE.parent / "raw-pool-coverage"
SEQUENCE = HERE.parent / "157-343-signal-check"
sys.path.insert(0, str(RAW))
from contexts import archive_validation, build


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs(archive, domain):
    history, contexts = build(archive, domain)
    user = archive if archive.name == "user" else archive / "user"
    for ctx in contexts:
        if ctx["expected"] is None:
            continue
        body = archive_validation.read_record(user / (ctx["id"] + ".json.gz"))
        stage, = body["models"]["user"]["stages"]
        ctx["others"] = stage["generationContext"]["otherNumbers"]
        if "suffixComparison" in stage and stage["suffixComparison"] is not None:
            ctx["prior_suffixes"] = stage["suffixComparison"]["priorSuffixes"]
    return history, contexts


def jsonline(row):
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"


def encode_inputs(history, contexts):
    draws = "round\tgroup\tnumber\n" + "".join(f"{r}\t{g}\t{n}\n" for r, (g, n) in sorted(history.items()))
    data = "".join(jsonline({k: v for k, v in c.items() if k != "expected"}) for c in contexts)
    return draws.encode(), data.encode()


def generate(work, history, contexts):
    classes = ROOT / "app/build/tmp/kotlin-classes/debug"
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    stdlib_cache = Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0"
    stdlib = next(stdlib_cache.glob("*/kotlin-stdlib-2.2.0.jar"))
    cp = os.pathsep.join(map(str, (work, classes, stdlib, sdk / "platforms/android-35/android.jar")))
    sources = []
    for src in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
        body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", src.read_text())
        body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
        target = work / src.name
        with target.open("x") as f:
            f.write(body)
        sources.append(target)
    if len(sources) != 6:
        raise RuntimeError("Android SDK JSON 소스 6개가 필요합니다.")
    drivers = [HERE.parent / "157-328-suffix-scope/SuffixReplay.java", HERE / "StageKernel.java", HERE / "StageReplay.java"]
    subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *sources, *drivers], check=True)
    paths = [work / "history.tsv", work / "contexts.jsonl"]
    for path, data in zip(paths, encode_inputs(history, contexts)):
        with path.open("xb") as f:
            f.write(data)
    stages = work / "generated.jsonl"
    subprocess.run([jdk / "bin/java", "-Xmx600m", "-cp", cp, "com.habittracker.ui.lotto.StageReplay",
                    *paths, stages], check=True)
    package = Path("com/habittracker/ui/lotto")
    evidence = [*drivers, HERE / "plan.json", HERE / "replay.py", RAW / "contexts.py",
                HERE.parent / "phone-shortlist-study/load_archives.py"]
    for name in ("PensionLotteryGeneratorViewModel", "PensionLotteryViewModel"):
        evidence.extend([ROOT / "app/src/main/java" / package / (name + ".kt"),
                         classes / package / (name + "Kt.class")])
    with (work / "complete.json").open("x") as f:
        json.dump({"generated_sha256": digest(stages), "input_sha256": digest(paths[1]),
                   "java": subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0],
                   "study_sha256": {str(p.relative_to(ROOT)): digest(p) for p in evidence}}, f)


def finish(work, archive, domain, output, history, contexts):
    from verify_stages import verify_and_normalize
    from score import score
    record = json.loads((work / "complete.json").read_text())
    stages = work / "generated.jsonl"
    if digest(stages) != record["generated_sha256"]:
        raise ValueError("생성 결과 해시 불일치")
    for path, data in zip((work / "history.tsv", work / "contexts.jsonl"), encode_inputs(history, contexts)):
        if path.read_bytes() != data:
            raise ValueError("생성 당시 입력 불일치")
    if any(digest(ROOT / name) != value for name, value in record["study_sha256"].items()):
        raise ValueError("생성 소스가 실행 당시와 다릅니다.")
    with stages.open() as f:
        rows, counts = verify_and_normalize([json.loads(l) for l in f], contexts, archive, RAW, SEQUENCE)
    frozen, result = output / "frozen-stages.jsonl.gz", output / "results.json"
    output.mkdir(parents=True, exist_ok=True)
    if frozen.exists() or result.exists():
        raise FileExistsError("기존 결과를 보존하려면 새 출력 폴더를 지정하세요.")
    with frozen.open("xb") as f, gzip.GzipFile(fileobj=f, mode="wb", filename="", mtime=0) as compressed:
        for row in rows:
            compressed.write(jsonline(row).encode())
    with gzip.open(frozen, "rt") as f:
        report = score([json.loads(l) for l in f], history)
    record["study_sha256"].update({str(p.relative_to(ROOT)): digest(p) for p in
                                   (HERE / "verify_stages.py", HERE / "score.py", RAW / "results.json",
                                    SEQUENCE / "results.json")})
    report.update(verification=counts, phone_draws_sha256=digest(domain / "draws.json"),
                  frozen_sha256=digest(frozen), **record)
    with result.open("x") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("generate", "finish"))
    parser.add_argument("archive", type=Path)
    parser.add_argument("pension_extract", type=Path)
    parser.add_argument("work", type=Path, help="이번 실행의 임시 폴더")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    history, contexts = inputs(args.archive, args.pension_extract)
    if args.action == "generate":
        generate(args.work, history, contexts)
    else:
        finish(args.work, args.archive, args.pension_extract, args.output, history, contexts)
