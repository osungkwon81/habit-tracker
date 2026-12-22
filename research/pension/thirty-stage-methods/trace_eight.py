"""Post-selection diagnostic of the two sources of case 8's 50 seats."""
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import replay

HERE, OLD, WIDE, ROOT = replay.HERE, replay.OLD, replay.WIDE, replay.ROOT
TYPES = ("APPEARED", "COLD_MIX")


def replace_once(source, a, b):
    if source.count(a) != 1:
        raise ValueError("고정된 Java 드라이버의 진단 위치 불일치")
    return source.replace(a, b)


def run_driver(work, draws, inputs):
    original = (HERE / "ThirtyReplay.java").read_text()
    java = replace_once(original, "class ThirtyReplay", "class TraceEight")
    java, count = re.subn(r"int\[\] ARMS = \{[-,0-9]+\};", "int[] ARMS = {8};", java)
    if count != 1:
        raise ValueError("8번 전용 실행을 준비할 수 없습니다.")
    java = replace_once(java, "var rawSet = new HashSet<>", """var oldList = SuffixReplay.numbers(source.shortlist());
        var newList = SuffixReplay.numbers(shortlist);
        for (int i = 0; i < 25; i++) {
            if (!newList.get(2*i).equals(oldList.get(i)) || oldList.contains(newList.get(2*i+1))) {
                throw new IllegalStateException("8번 압축 좌석 출처 불일치");
            }
        }
        var rawSet = new HashSet<>""")
    java = replace_once(java, 'return out.put("selected"', 'return out.put("trace_order", new JSONArray(shortlist)).put("selected"')
    src = work / "TraceEight.java"
    src.write_text(java)
    sdk = Path(os.environ.get("ANDROID_HOME") or Path.home() / "Library/Android/sdk")
    jdk = Path(os.environ.get("REPLAY_JDK") or "/Applications/Android Studio 3.app/Contents/jbr/Contents/Home")
    stdlib = Path.home() / ".gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.0"
    cp = os.pathsep.join(str(p) for p in (work, ROOT / "app/build/tmp/kotlin-classes/debug",
                                         next(stdlib.glob("*/kotlin-stdlib-2.2.0.jar")), sdk / "platforms/android-35/android.jar"))
    sources = []
    for path in sorted((sdk / "sources/android-32/org/json").glob("*.java")):
        s = re.sub(r"(?m)^import (?:static )?(?:android|libcore)\..*;\s*$", "", path.read_text())
        s = re.sub(r"@(SystemApi|libcore\.api\.CorePlatformApi)\([^)]*\)|@(NonNull|Nullable|UnsupportedAppUsage)\b", "", s)
        target = work / path.name
        target.write_text(s)
        sources.append(target)
    if len(sources) != 6:
        raise ValueError("Android SDK JSON 소스 6개 필요")
    helpers = [HERE.parent / "157-328-suffix-scope/SuffixReplay.java", OLD / "StageKernel.java", OLD / "StageReplay.java",
               WIDE / "WidePolicies.java", *(p for p in sorted(HERE.glob("Thirty*.java")) if p.name != "ThirtyReplay.java")]
    subprocess.run([jdk / "bin/javac", "-proc:none", "-cp", cp, "-d", work, *sources, *helpers, src], check=True)
    (work / "draws.tsv").write_bytes(draws)
    (work / "contexts.jsonl").write_bytes(inputs)
    out = work / "trace.jsonl.gz"
    subprocess.run([jdk / "bin/java", "-Xmx650m", "-cp", cp, "com.habittracker.ui.lotto.TraceEight",
                    work / "draws.tsv", work / "contexts.jsonl", out], check=True)
    return out, hashlib.sha256(java.encode()).hexdigest()


def verify(trace, frozen):
    with gzip.open(frozen, "rt") as f:
        refs = {r["id"]: r for r in map(json.loads, f) if r["arm"] == 8}
    verified = []
    with gzip.open(trace, "rt") as f:
        for r in map(json.loads, f):
            stages = r["pools"] if "pools" in r else {"single": r}
            orders = {}
            for t, stage in stages.items():
                order = stage.pop("trace_order")
                if len(order) != 50 or len(set(order)) != 50 or not all(re.fullmatch(r"[0-9]{6}", n) for n in order):
                    raise ValueError("8번 진단의 여섯 자리 압축 목록 오류")
                if hashlib.sha256(",".join(order).encode("ascii")).hexdigest() != stage["short_hash"]:
                    raise ValueError("8번 압축 목록 순서의 해시 오류")
                orders[t] = order
            if r != refs.pop(r["id"]):
                raise ValueError(f"{r['id']}: 고정 결과와 불일치")
            verified.append((r, orders))
    if refs or len(verified) != 955:
        raise ValueError("고정된 8번 955건 전체의 재생이 필요합니다.")
    return verified


def source(index):
    return "outside" if index % 2 else "retained"


def add(groups, key, r, categories):
    counts, rounds = groups.setdefault(key, (Counter(), {}))
    counts["evaluated"] += 1
    category = "both" if len(categories) == 2 else next(iter(categories), "neither")
    counts[category] += 1
    if categories:
        rounds.setdefault(category, []).append(r["round"])


def score(verified, history):
    groups = {}
    for r, orders in verified:
        segment = r["segment"]
        if segment == "pending":
            continue
        win = history[r["round"]][1][-3:]
        short = {source(i) for order in orders.values() for i, n in enumerate(order) if n[-3:] == win}
        add(groups, segment + "_short", r, short)
        if "pools" in r:
            for count in (5, 10):
                chosen = {source(orders[TYPES[i % 2]].index(n)) for i, n in enumerate(r["picks"][:count]) if n[-3:] == win}
                add(groups, segment + str(count), r, chosen)
        else:
            n = r["selected"]
            chosen = {source(orders["single"].index(n))} if n and n[-3:] == win else set()
            add(groups, segment, r, chosen)
    return {k: {**{key: c[key] for key in ("evaluated", "retained", "outside", "both", "neither")},
                "hit_round_nos": {kind: sorted(set(r)) for kind, r in rounds.items()}}
            for k, (c, rounds) in groups.items()}


def main(archive, domain):
    frozen = HERE / "frozen.jsonl.gz"
    manifest = json.loads((HERE / "generation.json").read_text())
    if replay.sha(frozen) != manifest["frozen_sha256"] or replay.sha(domain / "draws.json") != manifest["draws_sha256"]:
        raise ValueError("원본 실험 또는 당첨 데이터 해시 불일치")
    if any(replay.sha(ROOT / p) != value for p, value in manifest["study_sha256"].items()):
        raise ValueError("실험 당시 소스와 다릅니다.")
    history, contexts = replay.previous.inputs(archive, domain)
    draws, inputs = replay.previous.encode_inputs(history, contexts)
    if hashlib.sha256(inputs).hexdigest() != manifest["inputs_sha256"]:
        raise ValueError("기존 입력 맥락과 다릅니다.")
    with tempfile.TemporaryDirectory(prefix="pension-eight-diagnostic-") as tmp:
        trial, driver_hash = run_driver(Path(tmp), draws, inputs)
        verified = verify(trial, frozen)
    groups = score(verified, history)
    results = json.loads((HERE / "results.json").read_text())
    eight = results["methods"]["8"]
    if results["frozen_sha256"] != manifest["frozen_sha256"]:
        raise ValueError("진단 대상과 기존 채점의 고정 결과 불일치")
    for key, detail in groups.items():
        short = key.endswith("_short")
        name = key.removesuffix("_short")
        if short and name in ("sequence", "replicate", "third"):
            name += "5"
        reference = eight[name]["hits"]["short" if short else "final"]
        if reference != sum(detail[source] for source in ("retained", "outside", "both")):
            raise ValueError(f"{key}: 적중 수와 이전 채점 결과 불일치")
    report = {"type": "사후 출처 진단", "frozen_sha256": manifest["frozen_sha256"],
              "diagnostic_driver_sha256": driver_hash, "script_sha256": replay.sha(Path(__file__)),
              "matched_all_fields": len(verified), "unscored_pending": sum(r["segment"] == "pending" for r, _ in verified),
              "definition": "retained는 기존 상위 25개만 적중, outside는 기존 50개 밖에서 추가한 25개만 적중, both는 같은 발급 묶음에서 양쪽 적중이다.",
              "groups": groups}
    with (HERE / "trace-eight.json").open("x") as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
        out.write("\n")
    print(json.dumps({k: {j: v[j] for j in ("retained", "outside", "both")} for k, v in groups.items()}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
