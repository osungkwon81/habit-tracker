"""Replay the raw phone generator and freeze its six coverage policies before scoring."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from contexts import build
from methods import policies
from score_raw import score


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def raw_stream(work, root, history, contexts):
    here = Path(__file__).resolve().parent
    classes = root / "app/build/tmp/kotlin-classes/debug"
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    stdlib_cache = Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0"
    stdlib = next(stdlib_cache.glob("*/kotlin-stdlib-2.2.0.jar"))
    cp = os.pathsep.join(map(str, (work, classes, stdlib, sdk / "platforms/android-35/android.jar")))
    json_sources = []
    for source in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
        # Preserve SDK JSON parsing on the desktop JVM, omitting Android-only annotations.
        body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", source.read_text())
        body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
        target = work / source.name
        target.write_text(body)
        json_sources.append(target)
    if len(json_sources) != 6:
        raise RuntimeError("Android SDK 32 JSON 소스 6개가 필요합니다.")
    drivers = [here.parent / "157-328-suffix-scope/SuffixReplay.java", here / "RawStream.java"]
    subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *json_sources, *drivers], check=True)
    draws = work / "draws.tsv"
    with draws.open("x") as f:
        f.write("round\tgroup\tnumber\n")
        for r, (g, number) in sorted(history.items()):
            f.write(f"{r}\t{g}\t{number}\n")
    inputs = work / "contexts.jsonl"
    with inputs.open("x") as f:
        for ctx in contexts:
            f.write(json.dumps(ctx, ensure_ascii=False, separators=(",", ":")) + "\n")
    stream = work / "eligible.tsv.gz"
    subprocess.run([jdk / "bin/java", "-Xmx600m", "-cp", cp, "com.habittracker.ui.lotto.RawStream",
                    draws, inputs, stream], check=True)
    grouped = defaultdict(list)
    with gzip.open(stream, "rt", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != ["id", "attempt", "number"]:
            raise ValueError("후보 생성 순서 파일 형식 오류")
        for row in reader:
            grouped[row["id"]].append((int(row["attempt"]), row["number"]))
    if grouped.keys() - {ctx["id"] for ctx in contexts}:
        raise ValueError("계획에 없는 생성 원본 ID")
    return grouped, digest(inputs), subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0]


def freeze(path, contexts, streams):
    verified = 0
    with path.open("xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as f:
        for ctx in contexts:
            variants = policies(streams.get(ctx["id"], []))
            if ctx.get("expected") is not None:
                if variants["baseline"]["numbers"] != ctx["expected"]:
                    raise ValueError(f"휴대폰 저장 원본의 순서 또는 내용 불일치 {ctx['id']}")
                verified += 1
            for name, result in variants.items():
                numbers = result["numbers"]
                row = {key: ctx[key] for key in ("id", "segment", "round", "type")}
                row.update(method=name, pool_size=len(numbers), attempts=result["attempts"],
                           target_met=result["target_met"], fallback_count=result["fallback_count"],
                           suffixes=sorted({n[-3:] for n in numbers}),
                           pool_hash=hashlib.sha256(",".join(numbers).encode("ascii")).hexdigest())
                f.write((json.dumps(row, separators=(",", ":")) + "\n").encode())
    return verified


def run(archive, domain, output):
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    output.mkdir(parents=True, exist_ok=True)
    frozen = output / "frozen-pools.jsonl.gz"
    report = output / "results.json"
    if frozen.exists() or report.exists():
        raise FileExistsError("기존 실험을 보존하려면 새 출력 폴더를 지정하세요.")
    files = [here / name for name in ("plan.json", "contexts.py", "methods.py", "score_raw.py", "RawStream.java", "replay.py")]
    files += [here.parent / "phone-shortlist-study/load_archives.py", here.parent / "phone-shortlist-study/frozen-shortlists.jsonl",
              here.parent / "157-328-suffix-scope/SuffixReplay.java"]
    base = Path("com/habittracker/ui/lotto")
    for name in ("PensionLotteryGeneratorViewModel", "PensionLotteryViewModel"):
        files.extend([root / "app/src/main/java" / base / (name + ".kt"),
                      root / "app/build/tmp/kotlin-classes/debug" / base / (name + "Kt.class")])
    evidence = {str(p.relative_to(root)): digest(p) for p in files}
    history, contexts = build(archive, domain)
    with tempfile.TemporaryDirectory(prefix="pension-raw-coverage-") as tmp:
        streams, ctx_hash, java = raw_stream(Path(tmp), root, history, contexts)
        verified = freeze(frozen, contexts, streams)
    with gzip.open(frozen, "rt") as f:
        rows = [json.loads(line) for line in f]
    result = score(rows, history)
    result.update(verified_archived_raw_pools=verified, study_sha256=evidence, context_sha256=ctx_hash,
                  phone_draws_sha256=digest(domain / "draws.json"), frozen_sha256=digest(frozen), java=java)
    with report.open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
    print(f"생성 조건 {len(contexts)}건, 기기 원본 순서 재현 {verified}건, 고정 목록 {len(rows)}건")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("pension_extract", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    run(args.archive, args.pension_extract, args.output)
