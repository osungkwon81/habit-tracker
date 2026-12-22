"""Generate and freeze all cases, then verify the controls and score in a separate pass."""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = HERE.parent / "raw-to-final"
WIDE = HERE.parent / "twenty-stage-methods"
prior = importlib.util.spec_from_file_location("prior_replay", OLD / "replay.py")
previous = importlib.util.module_from_spec(prior)
prior.loader.exec_module(previous)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(f.read()).hexdigest()


def generate(archive, domain, output):
    history, contexts = previous.inputs(archive, domain)
    draws, inputs = previous.encode_inputs(history, contexts)
    old_result = json.loads((OLD / "results.json").read_text())
    if hashlib.sha256(inputs).hexdigest() != old_result["input_sha256"] or sha(domain / "draws.json") != old_result["phone_draws_sha256"]:
        raise ValueError("직전 연구와 휴대폰 입력이 다릅니다.")
    wide_manifest = json.loads((WIDE / "generation.json").read_text())
    if (sha(WIDE / "frozen.jsonl.gz") != wide_manifest["frozen_sha256"] or
            any(sha(ROOT / name) != value for name, value in wide_manifest["study_sha256"].items())):
        raise ValueError("직전 20개 실험의 입력 소스 또는 고정 결과가 다릅니다.")
    files = [HERE / "plan.json", HERE / "replay.py", *sorted(HERE.glob("Thirty*.java")),
             WIDE / "generation.json", WIDE / "WidePolicies.java",
             OLD / "results.json", *[ROOT / name for name in old_result["study_sha256"]]]
    if any(sha(ROOT / name) != value for name, value in old_result["study_sha256"].items()):
        raise ValueError("기준 앱 또는 실험 소스 해시 불일치")
    sources_sha = {str(p.relative_to(ROOT)): sha(p) for p in files}
    output.mkdir(parents=True, exist_ok=True)
    final = output / "frozen.jsonl.gz"
    manifest = output / "generation.json"
    if final.exists() or manifest.exists():
        raise FileExistsError("보존된 실험과 다른 출력 폴더를 선택하세요.")
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    libs = Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0"
    with tempfile.TemporaryDirectory(prefix="pension-thirty-") as tmp:
        work = Path(tmp)
        cp = os.pathsep.join(map(str, (work, ROOT / "app/build/tmp/kotlin-classes/debug",
                                        next(libs.glob("*/kotlin-stdlib-2.2.0.jar")), sdk / "platforms/android-35/android.jar")))
        sources = []
        for source in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
            body = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", source.read_text())
            body = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", body)
            target = work / source.name
            target.write_text(body)
            sources.append(target)
        if len(sources) != 6:
            raise RuntimeError("Android SDK JSON 소스 6개 필요")
        drivers = [HERE.parent / "157-328-suffix-scope/SuffixReplay.java", OLD / "StageKernel.java",
                   OLD / "StageReplay.java", WIDE / "WidePolicies.java", *sorted(HERE.glob("Thirty*.java"))]
        subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *sources, *drivers], check=True)
        (work / "draws.tsv").write_bytes(draws)
        (work / "contexts.jsonl").write_bytes(inputs)
        frozen = work / "generated.gz"
        subprocess.run([jdk / "bin/java", "-Xmx650m", "-cp", cp, "com.habittracker.ui.lotto.ThirtyReplay",
                        work / "draws.tsv", work / "contexts.jsonl", frozen], check=True)
        with frozen.open("rb") as src, final.open("xb") as dest:
            shutil.copyfileobj(src, dest)
    with manifest.open("x") as f:
        json.dump({"frozen_sha256": sha(final), "inputs_sha256": hashlib.sha256(inputs).hexdigest(),
                   "draws_sha256": sha(domain / "draws.json"), "study_sha256": sources_sha,
                   "java": subprocess.check_output([jdk / "bin/java", "--version"], text=True).splitlines()[0]},
                  f, ensure_ascii=False, indent=2)


def score(domain, output):
    from score30 import analyze
    from verify30 import verify
    manifest = json.loads((output / "generation.json").read_text())
    frozen = output / "frozen.jsonl.gz"
    if sha(frozen) != manifest["frozen_sha256"] or sha(domain / "draws.json") != manifest["draws_sha256"]:
        raise ValueError("고정된 후보 또는 당첨 이력 해시 불일치")
    if any(sha(ROOT / p) != value for p, value in manifest["study_sha256"].items()):
        raise ValueError("생성 시점의 계획 또는 소스와 다릅니다.")
    # The same 1,000 suffix strings occur throughout the frozen comparison.
    vocabulary = {f"{i:03}": f"{i:03}" for i in range(1000)}
    def compact(obj):
        for key in ("raw", "short"):
            if key in obj:
                obj[key] = [vocabulary[s] for s in obj[key]]
        return obj
    with gzip.open(frozen, "rt") as f:
        rows = [json.loads(line, object_hook=compact) for line in f]
    checks = verify(rows, WIDE)
    data = json.loads((domain / "draws.json").read_text())
    history = {row["round_no"]: (row["group_no"], row["winning_number"]) for row in data}
    result = analyze(rows, history)
    result["verification"] = checks
    result["frozen_sha256"] = manifest["frozen_sha256"]
    result["score_sha256"] = {p.name: sha(p) for p in (HERE / "score30.py", HERE / "verify30.py", WIDE / "analyze.py")}
    with (output / "results.json").open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["generate", "score"])
    p.add_argument("archive", type=Path)
    p.add_argument("domain", type=Path)
    p.add_argument("--output", type=Path, default=HERE)
    args = p.parse_args()
    if args.action == "generate":
        generate(args.archive, args.domain, args.output)
    else:
        score(args.domain, args.output)
