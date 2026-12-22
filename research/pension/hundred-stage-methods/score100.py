"""Verify and score consecutive frozen hundred-case blocks, retaining only compact observations."""
from collections import Counter, defaultdict
import gzip
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from itertools import groupby
import json
from math import comb
from pathlib import Path
from statistics import mean
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS = HERE.parent / "thirty-stage-methods"
SCORES = HERE.parent / "twenty-stage-methods" / "analyze.py"
_spec = spec_from_file_location("pension_hundred_stage_common", SCORES)
prior = module_from_spec(_spec)
sys.modules[_spec.name] = prior
_spec.loader.exec_module(prior)

CASES = tuple(range(1, 101))
REFERENCE_ARMS = {0: 0, -1: -1, 8: -8, -12: -12, -14: -14, -17: -17}
ARMS = (*REFERENCE_ARMS.values(), *CASES)
ARM_SET = set(ARMS)
SEEDS = {"sequence": "seq", "replicate": "rep", "third": "tri"}
SINGLES = ("historical", "phone", "pending")
BUDGETS = (5, 10)
TESTS = len(CASES) * len(BUDGETS)


def file_sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def digest_row(row):
    data = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).digest()


def reference_hashes(draw_hash, input_hash):
    frozen = PREVIOUS / "frozen.jsonl.gz"
    sha = file_sha(frozen)
    generation = load(PREVIOUS / "generation.json")
    prior.require(generation["frozen_sha256"] == sha == load(PREVIOUS / "results.json")["frozen_sha256"],
                  "직전 30개 연구 고정 결과 해시 불일치")
    prior.require(generation["draws_sha256"] == draw_hash and generation["inputs_sha256"] == input_hash,
                  "직전 30개 연구의 추첨 이력 또는 발급 조건이 다릅니다.")
    refs = {}
    with gzip.open(frozen, "rt") as f:
        for line in f:
            row = json.loads(line)
            if row["arm"] not in REFERENCE_ARMS:
                continue
            row["arm"] = REFERENCE_ARMS[row["arm"]]
            key = row["id"], row["arm"]
            prior.require(key not in refs, f"직전 연구 중복 {key}")
            refs[key] = digest_row(row)
    prior.require(len(refs) == 955 * len(REFERENCE_ARMS), "직전 연구 기준 행 수 불일치")
    return refs, sha


def isolate(record):
    for raw in range(5):
        first = 1 + 20 * raw
        if raw == 0:
            prior.require(record[first]["raw_hash"] == record[0]["raw_hash"], "현행 원본 재현 실패")
            prior.require(record[first]["short_hash"] == record[-8]["short_hash"], "이전 8번 압축 재현 실패")
        for short in range(5):
            first_short = first + 4 * short
            for arm in range(first_short, first_short + 4):
                prior.require(record[arm]["raw_hash"] == record[first]["raw_hash"], "같은 조건 원본 불일치")
                prior.require(record[arm]["short_hash"] == record[first_short]["short_hash"], "같은 조건 압축 불일치")


def stage_counts(stage, counts):
    raw, short = stage["raw_count"], stage["short_count"]
    prior.require(type(raw) is int and type(short) is int and 0 <= short <= min(50, raw) and raw <= 250,
                  "실제 원본 또는 압축 개수 오류")
    prior.require(len(stage["raw"]) <= raw and len(stage["short"]) <= short, "끝 세 자리 종류 수 초과")
    prior.require(stage["failure"] or (raw == 250 and short == 50), "불완전 원본·압축 성공 처리")
    counts["stages"] += 1
    counts["raw_under_250"] += raw < 250
    counts["short_under_50"] += short < 50
    counts["failed_stages"] += bool(stage["failure"])


def index_study(frozen, refs):
    groups = defaultdict(dict)
    diagnostics, failed_segments = Counter(), Counter()
    seen, matched = set(), Counter()
    with gzip.open(frozen, "rt") as f:
        for ident, lines in groupby(map(json.loads, f), key=lambda row: row["id"]):
            record = {}
            for row in lines:
                arm = row["arm"]
                prior.require(type(arm) is int and arm in ARM_SET and arm not in record, f"{ident} 방식 오류")
                record[arm] = row
            prior.require(ident not in seen and set(record) == ARM_SET, f"{ident} 비교 방식 누락 또는 중복")
            seen.add(ident)
            base = record[0]
            seg, r, kind = base["segment"], base["round"], base.get("type")
            prior.require(type(r) is int and seg in (*SEEDS, *SINGLES), f"{ident} 회차·구간 오류")
            if seg in SINGLES:
                prior.require(kind in prior.TYPES, f"{ident} 발급 유형 오류")
                isolate(record)
            else:
                prior.require(r in prior.ROUNDS and ident == f"{SEEDS[seg]}-{r}", "순차 재생 회차·ID 오류")
            for arm, row in record.items():
                prior.require((row["segment"], row["round"], row.get("type")) == (seg, r, kind),
                              f"{ident}/{arm} 발급 조건 차이")
                if arm in REFERENCE_ARMS.values():
                    prior.require(refs.pop((ident, arm), None) == digest_row(row), f"{ident}/{arm} 기존 기록과 불일치")
                    matched[seg] += 1
                diagnostics["failed_rows"] += bool(row["failure"])
                failed_segments[seg] += bool(row["failure"])
                if seg in SEEDS:
                    for pool in row["pools"].values():
                        stage_counts(pool, diagnostics)
                    for n, obs in prior.sequence(row, ident).items():
                        dest = groups[f"{seg}{n}"].setdefault(r, {})
                        prior.require(arm not in dest, "순차 회차·방식 중복")
                        dest[arm] = obs
                else:
                    stage_counts(row, diagnostics)
                    raw, short, final, attempts = prior.pool(row, ident)
                    key = (r, kind) if seg in ("historical", "pending") else (r, ident, kind)
                    dest = groups[seg].setdefault(key, {})
                    prior.require(arm not in dest, "단독 회차·방식 중복")
                    dest[arm] = prior.Observation(r, raw, short, final, bool(final), attempts)
    prior.require(not refs and len(seen) == 955, "대응되는 이전 고정 결과 또는 생성 조건 누락")
    prior.require(set(groups["historical"]) == {(r, t) for r in prior.ROUNDS for t in prior.TYPES},
                  "단독 재생 회차 누락")
    prior.require(Counter(k[0] for k in groups["phone"]) == {342: 5, 343: 23}, "기기 발급 조건 누락")
    prior.require(set(groups["pending"]) == {(344, t) for t in prior.TYPES}, "미추첨 발급 조건 누락")
    for s in SEEDS:
        for n in BUDGETS:
            prior.require(set(groups[f"{s}{n}"]) == prior.ROUNDS, "연속 발급 회차 누락")
    verification = {"rows": len(seen) * len(ARMS), "contexts": len(seen), "verified_reference_rows": sum(matched.values()),
                    "reference_rows_by_segment": dict(matched), "fixed_contexts_checked": 400,
                    "diagnostics": {**diagnostics, "failed_rows_by_segment": dict(failed_segments)}}
    return groups, verification


def diversity(records):
    distinct, suffix_counts, overlaps = [], [], []
    for ways in records.values():
        selected = [ways[i].final for i in CASES if ways[i].complete]
        suffix_counts.extend(x.bit_count() for x in selected)
        if len(selected) != len(CASES):
            continue
        distinct.append(len(set(selected)))
        # Counting each suffix once per pair avoids a quadratic comparison among 100 case outputs.
        freq = Counter()
        for mask in selected:
            while mask:
                bit = mask & -mask
                freq[bit] += 1
                mask ^= bit
        overlaps.append(sum(comb(c, 2) for c in freq.values()) / comb(len(CASES), 2))
    def extent(xs):
        return {"mean": mean(xs), "min": min(xs), "max": max(xs)} if xs else None
    return {"complete_rounds": len(distinct), "distinct_set_count": extent(distinct),
            "mean_pairwise_suffix_overlap": mean(overlaps) if overlaps else None,
            "final_unique_suffixes": extent(suffix_counts)}


def paired_test(pairs, winners):
    cells = Counter((bool(a.final & winners[a.round]), bool(b.final & winners[b.round]))
                    for a, b in pairs if a.complete and b.complete)
    g, l = cells[False, True], cells[True, False]
    n, d = sum(cells.values()), g + l
    p = min(1.0, 2 * sum(comb(d, j) for j in range(min(g, l)+1)) / 2**d)
    return {"paired": n, "incomplete_pairs": len(pairs) - n, "gained": g, "lost": l,
            "both": cells[True, True], "neither": cells[False, False], "difference_pp": 100*(g-l)/n if n else None,
            "p_exact": p if n else None, "p_bonferroni200": min(1., TESTS*p) if n else None,
            "ci95_pp": prior.paired_interval(g, l, n, .05) if n else None,
            "ci95_bonferroni200_pp": prior.paired_interval(g, l, n, .05/TESTS) if n else None}


def summarize(groups, wins):
    methods = {}
    tests = {str(n): {} for n in BUDGETS}
    nominees = {}
    for arm in ARMS:
        rec = {}
        for group, records in groups.items():
            pairs = [(v[0], v[arm]) for v in records.values()]
            rec[group] = prior.summary(pairs, None if group == "pending" else wins)
            if group == "phone":
                rec["phone_by_round"] = {str(r): prior.summary([(a,b) for a,b in pairs if a.round == r], wins)
                                         for r in (342,343)}
            if group not in SINGLES:
                rec[f"early_{group}"] = prior.summary([(a,b) for a,b in pairs if a.round <= 279], wins)
                rec[f"late_{group}"] = prior.summary([(a,b) for a,b in pairs if a.round >= 280], wins)
                for n in BUDGETS:
                    if arm in CASES and group == f"sequence{n}":
                        tests[str(n)][str(arm)] = paired_test(pairs, wins)
        methods[str(arm)] = rec
    for n in BUDGETS:
        def rank(i):
            h = [methods[str(i)][f"early_{s}{n}"]["hits"]["final"] for s in ("sequence", "replicate")]
            return min(h), sum(h), -i
        nominees[str(n)] = max(CASES, key=rank)
    return {"methods": methods, "primary_paired": tests, "nominees": nominees}


def run(domain: Path, output: Path):
    domain, output = Path(domain), Path(output)
    manifest = load(output / "generation.json")
    frozen = output / "frozen.jsonl.gz"
    prior.require(file_sha(frozen) == manifest["frozen_sha256"], "이번 생성 후보 해시 불일치")
    draw_file = domain / "draws.json"
    draw_hash = file_sha(draw_file)
    prior.require(draw_hash == manifest["draws_sha256"], "기기 당첨 이력 해시 불일치")
    prior.require(all(file_sha(ROOT / name) == value for name, value in manifest["study_sha256"].items()),
                  "생성 시점의 소스 또는 계획 해시 불일치")
    refs, old_hash = reference_hashes(draw_hash, manifest["inputs_sha256"])
    groups, verification = index_study(frozen, refs)
    verification["reference_sha256"] = old_hash
    verification["diversity"] = {s: {str(n): diversity(groups[f"{s}{n}"]) for n in BUDGETS} for s in SEEDS}
    wins = {}
    for row in load(draw_file):
        r, number = row["round_no"], row["winning_number"]
        prior.require(r not in wins and prior.SIX.fullmatch(number), "당첨 이력 회차·번호 오류")
        wins[r] = prior.BITS[number[-3:]]
    prior.require(set(wins) == set(range(1,344)), "기기 1~343회 당첨 이력 누락")
    result = summarize(groups, wins)
    result.update(metric="보조 지표 · 일반 5등 이상(끝 세 자리 연속 일치)", verification=verification,
                  frozen_sha256=manifest["frozen_sha256"],
                  score_sha256={p.name: file_sha(p) for p in (Path(__file__), SCORES)})
    with (output / "results.json").open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
