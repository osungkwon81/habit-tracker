"""Cross-check the two frozen controls and quantify how often the alternatives actually choose different tickets."""
from collections import Counter
import gzip
import hashlib
from itertools import combinations
import json
from pathlib import Path
from statistics import mean


CASES = range(1, 21)
ARMS = {-1, 0, *CASES}
STAGE_KEYS = ("raw_hash", "short_hash", "raw_count", "short_count", "selected", "attempts", "failure")


def same(condition, detail):
    if not condition:
        raise ValueError(detail)


def compare_stage(stage, ref, label):
    for key in STAGE_KEYS:
        same(stage[key] == ref[key], f"{label}: 기존 고정 결과와 {key} 불일치")
    for key in ("raw", "short"):
        same(set(stage[key]) == set(ref[key]) and len(stage[key]) == len(ref[key]),
             f"{label}: 기존 {key} 끝 세 자리 집합 불일치")


def check_references(by_id, previous_dir):
    previous_dir = Path(previous_dir)
    manifest = json.loads((previous_dir / "results.json").read_text())
    path = previous_dir / "frozen-stages.jsonl.gz"
    prior_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    same(prior_sha == manifest["frozen_sha256"], "기준 실험의 고정 결과 해시 불일치")
    seen = set()
    matched = {arm: Counter() for arm in (-1, 0)}
    with gzip.open(path, "rt") as file:
        for line in file:
            ref = json.loads(line)
            arm = {"baseline": 0, "distinct250": -1}[ref["method"]]
            key = ref["id"], arm
            same(key not in seen and ref["id"] in by_id, f"{key}: 기존 기준과 ID 불일치 또는 중복")
            seen.add(key)
            actual = by_id[ref["id"]][arm]
            segment = ref["segment"]
            same(actual["round"] == ref["round"] and actual["segment"] == segment, f"{key}: 회차·조건 불일치")
            if segment == "sequence":
                for k in ("picks", "failure"):
                    same(actual[k] == ref[k], f"{key}: 기존 순차 발급 {k} 불일치")
                same(set(actual["pools"]) == set(ref["pools"]), f"{key}: 순차 발급 유형 불일치")
                for typ, stage in ref["pools"].items():
                    compare_stage(actual["pools"][typ], stage, f"{key}/{typ}")
            else:
                same(actual["type"] == ref["type"], f"{key}: 단독 생성 유형 불일치")
                compare_stage(actual, ref, key)
            matched[arm][segment] += 1
    same(seen == {(run_id, arm) for run_id in by_id for arm in (-1, 0)}, "이전 고정 결과와 재생 ID 집합 불일치")
    expected = {"historical": 370, "phone": 28, "pending": 2, "sequence": 185}
    for count in matched.values():
        same(count == expected, "기존 생성과 대조한 구간별 수 불일치")
    return prior_sha, {str(arm): dict(c) for arm, c in matched.items()}


def isolate(group):
    run_id = group[0]["id"]
    for arm in range(6, 19):
        same(group[arm]["raw_hash"] == group[0]["raw_hash"], f"{run_id}/{arm}: 고정한 원본의 순서 해시 불일치")
    for arm in range(12, 19):
        same(group[arm]["short_hash"] == group[0]["short_hash"], f"{run_id}/{arm}: 고정한 압축 순서 해시 불일치")
    for case, source in ((19, 2), (20, 4)):
        same(group[case]["raw_hash"] == group[source]["raw_hash"], f"{run_id}/{case}: 결합 방식의 원본 해시 불일치")


def aggregate(values):
    return {"mean": mean(values), "minimum": min(values), "maximum": max(values)} if values else None


def diversity(sequence):
    ordered = sorted(sequence, key=lambda group: group[0]["round"])
    intersections = {arm: [] for arm in CASES}
    identical = Counter()
    counts, pair_overlap = [], []
    for group in ordered:
        active = {arm: frozenset(n[-3:] for n in group[arm]["picks"][:5])
                  for arm in [0, *CASES] if len(group[arm]["picks"]) >= 5}
        for arm in CASES:
            if 0 in active and arm in active:
                intersections[arm].append(len(active[arm] & active[0]))
                identical[arm] += active[arm] == active[0]
        if all(arm in active for arm in CASES):
            counts.append(len({active[arm] for arm in CASES}))
            pair_overlap.append(mean(len(active[a] & active[b]) for a, b in combinations(CASES, 2)))
    return {"sequence_rounds": len(ordered), "all_20_completed_5_rounds": len(counts),
            "distinct_5_suffix_sets_among_20": aggregate(counts),
            "mean_pairwise_intersection_among_20_across_complete_rounds": mean(pair_overlap) if pair_overlap else None,
            "versus_baseline": {
                str(arm): {"paired_rounds": len(v), "mean_common_suffix_count": mean(v) if v else None,
                           "identical_suffix_sets": identical[arm]}
                for arm, v in intersections.items()}}


def verify(rows, previous_dir):
    by_id = {}
    for row in rows:
        group = by_id.setdefault(row["id"], {})
        arm = row["arm"]
        same(type(arm) is int and arm in ARMS and arm not in group, f"{row['id']}/{arm}: 실험 번호 오류 또는 중복")
        group[arm] = row
    for run_id, group in by_id.items():
        same(group.keys() == ARMS, f"{run_id}: 20개 실험 또는 기준 방식 누락")
        for arm, row in group.items():
            same(row["segment"] == group[0]["segment"] and row["round"] == group[0]["round"]
                 and row.get("type") == group[0].get("type"), f"{run_id}/{arm}: 발급 조건 불일치")
    original = {run_id: group for run_id, group in by_id.items() if group[0]["segment"] != "replicate"}
    prior_sha, matches = check_references(original, previous_dir)
    sequences = []
    repeated = []
    single_count = 0
    for group in by_id.values():
        if group[0]["segment"] == "sequence":
            sequences.append(group)
        elif group[0]["segment"] == "replicate":
            repeated.append(group)
        else:
            isolate(group)
            single_count += 1
    same({(g[0]["id"], g[0]["round"]) for g in repeated} == {(f"rep-{r}", r) for r in range(157, 342)},
         "추가 시드 185회차 누락 또는 중복")
    return {"reference_sha256": prior_sha, "exact_control_rows_by_arm_and_segment": matches,
            "fixed_contexts_checked": single_count, "frozen_raw_comparisons": single_count * 15,
            "frozen_short_comparisons": single_count * 7, "final_five_diversity": diversity(sequences),
            "replicate_final_five_diversity": diversity(repeated)}
