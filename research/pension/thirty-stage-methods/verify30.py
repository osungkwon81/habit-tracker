"""Verify frozen reference arms and summarize the actually selected five- and ten-number suffix sets."""
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import combinations
import json
from pathlib import Path
from statistics import mean


CASES = tuple(range(1, 31))
PREVIOUS = {0: 0, -1: -1, 12: -12, 14: -14, 17: -17}
CONTROLS = set(PREVIOUS.values())
ARMS = CONTROLS | set(CASES)
ROUNDS = range(157, 342)
SINGLES = {"historical", "phone", "pending"}
TYPES = {"APPEARED", "COLD_MIX"}


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def references(groups, directory):
    path = Path(directory) / "frozen.jsonl.gz"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    for manifest in ("results.json", "generation.json"):
        saved = json.loads((path.parent / manifest).read_text())
        check(saved["frozen_sha256"] == digest, f"이전 실험 {manifest} 후보 해시 불일치")
    seen = set()
    counts = defaultdict(Counter)
    with gzip.open(path, "rt") as file:
        for line in file:
            ref = json.loads(line)
            if ref["arm"] not in PREVIOUS:
                continue
            arm = PREVIOUS[ref["arm"]]
            key = ref["id"], arm
            check(key not in seen and ref["id"] in groups, f"기준 기록 누락 또는 중복 {key}")
            seen.add(key)
            ref["arm"] = arm
            check(groups[ref["id"]][arm] == ref, f"기존 실험의 후보·압축·최종 또는 시도·실패 정보 불일치 {key}")
            counts[str(arm)][ref["segment"]] += 1
    expected = {(ident, arm) for ident, g in groups.items() if g[0]["segment"] in SINGLES | {"replicate", "sequence"}
                for arm in CONTROLS}
    check(seen == expected and len(seen) == 3850, "이전 실험의 대응 기준 기록 집합 오류")
    return digest, len(seen), {k: dict(v) for k, v in counts.items()}


def aggregate(values):
    return {"mean": mean(values), "min": min(values), "max": max(values)} if values else None


def diversity(groups, budget):
    counts, overlap, suffix_counts = [], [], []
    paired, identical = Counter(), Counter()
    for group in groups:
        active = {arm: frozenset(n[-3:] for n in row["picks"][:budget]) for arm, row in group.items()
                  if len(row["picks"]) >= budget}
        for arm in CASES:
            if arm not in active:
                continue
            suffix_counts.append(len(active[arm]))
            for ref in CONTROLS:
                if ref in active:
                    paired[arm, ref] += 1
                    identical[arm, ref] += active[arm] == active[ref]
        if all(i in active for i in CASES):
            counts.append(len({active[i] for i in CASES}))
            overlap.append(mean(len(active[a] & active[b]) for a, b in combinations(CASES, 2)))
    return {"complete_rounds": len(counts), "distinct_set_count": aggregate(counts),
            "mean_pairwise_suffix_overlap": mean(overlap) if overlap else None,
            "final_unique_suffixes": aggregate(suffix_counts),
            "versus_controls": {
                str(arm): {str(ref): {"paired": paired[arm, ref], "same_sets": identical[arm, ref]}
                           for ref in sorted(CONTROLS)} for arm in CASES}}


def isolate(group):
    fixed = group[0]
    for i in range(8, 26):
        check(group[i]["raw_hash"] == fixed["raw_hash"], f"{fixed['id']}/{i}: 단독 원본 변경")
    for i in range(16, 26):
        check(group[i]["short_hash"] == fixed["short_hash"], f"{fixed['id']}/{i}: 단독 압축 변경")
    for i, raw_arm in enumerate(range(2, 7), start=26):
        check(group[i]["raw_hash"] == group[raw_arm]["raw_hash"], f"{fixed['id']}/{i}: 결합 원본 불일치")


def stage_diagnostics(stage, label, counter):
    raw, short = stage["raw_count"], stage["short_count"]
    check(type(raw) is int and type(short) is int and 0 <= raw <= 250 and 0 <= short <= min(raw, 50),
          f"{label}: 후보 개수 오류")
    counter["stages"] += 1
    counter["raw_under_250"] += raw < 250
    counter["short_under_50"] += short < 50
    counter["failed_stages"] += bool(stage["failure"])
    check(stage["failure"] or (raw == 250 and short == 50), f"{label}: 미완성 후보를 성공 처리")


def verify(rows, previous_dir):
    groups = defaultdict(dict)
    for row in rows:
        arm, ident = row["arm"], row["id"]
        check(type(arm) is int and arm in ARMS and arm not in groups[ident], f"실험 번호 또는 중복 오류 {ident}/{arm}")
        groups[ident][arm] = row
    segments = defaultdict(list)
    diagnostics, failed = Counter(), Counter()
    for ident, group in groups.items():
        check(set(group) == ARMS, f"{ident}: 30개 실험 또는 다섯 기준 누락")
        head = group[0]
        segment = head["segment"]
        segments[segment].append(group)
        if segment in SINGLES:
            isolate(group)
        for arm, row in group.items():
            check((row["segment"], row["round"], row.get("type")) == (segment, head["round"], head.get("type")),
                  f"{ident}/{arm}: 회차·발급 조건 불일치")
            if row["failure"]:
                failed[segment] += 1
            if segment in SINGLES:
                stage_diagnostics(row, ident, diagnostics)
            else:
                for pool in row["pools"].values():
                    stage_diagnostics(pool, ident, diagnostics)
    check(len(groups) == 955, "전체 955개 생성 조건 누락")
    third, = (s for s in segments if s not in SINGLES | {"sequence", "replicate"})
    for s, prefix in (("sequence", "seq"), ("replicate", "rep"), (third, "tri")):
        check({(g[0]["id"], g[0]["round"]) for g in segments[s]} == {(f"{prefix}-{r}", r) for r in ROUNDS},
              f"{s}: 185개 독립 회차 범위·ID 불일치")
    check(Counter((g[0]["round"], g[0]["type"]) for g in segments["historical"]) ==
          Counter((r,t) for r in ROUNDS for t in TYPES), "단독 재생 회차·유형 불일치")
    check(Counter(g[0]["round"] for g in segments["phone"]) == {342:5, 343:23}, "휴대폰 완료 원본 수 오류")
    check(Counter((g[0]["round"],g[0]["type"]) for g in segments["pending"]) == Counter((344,t) for t in TYPES),
          "추첨 전 원본 수 오류")
    digest, matched, reference_counts = references(groups, previous_dir)
    return {"rows": len(groups)*len(ARMS), "contexts": len(groups), "verified_reference_rows": matched,
            "reference_sha256": digest, "matched_control_segments": reference_counts, "fixed_contexts_checked": 400,
            "diagnostics": {**diagnostics, "failed_rows": sum(failed.values()),
                            "failed_rows_by_segment": {s: failed[s] for s in segments}},
            "diversity": {s: {str(k): diversity(segments[s],k) for k in (5,10)}
                          for s in ("sequence","replicate",third)}}
