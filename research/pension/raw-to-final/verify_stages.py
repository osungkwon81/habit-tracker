"""Verify exact six-digit replay data before reducing candidate lists to three-digit suffixes."""
from collections import Counter
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re


METHODS = ("baseline", "distinct250")
TYPES = ("APPEARED", "COLD_MIX")
ROUNDS = range(157, 342)
SIX = re.compile(r"[0-9]{6}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def numbers(values, label):
    require(isinstance(values, list) and all(isinstance(n, str) and SIX.fullmatch(n) for n in values),
            f"{label}: 여섯 자리 번호 목록 오류")
    require(len(set(values)) == len(values), f"{label}: 여섯 자리 번호 중복")
    return values


def list_hash(values):
    return hashlib.sha256(",".join(values).encode("ascii")).hexdigest()


def checked_file(path, expected):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"{path.name}: 이전 결과 파일 해시 불일치")
    return path


def raw_references(directory):
    manifest = json.loads((directory / "results.json").read_text())
    path = checked_file(directory / "frozen-pools.jsonl.gz", manifest["frozen_sha256"])
    refs = {}
    with gzip.open(path, "rt") as stream:
        for line in stream:
            row = json.loads(line)
            if row["method"] in METHODS:
                key = row["id"], row["method"]
                require(key not in refs, f"{key}: 이전 원본 중복")
                refs[key] = row
    return refs


def sequence_references(directory):
    manifest = json.loads((directory / "results.json").read_text())
    path = checked_file(directory / "selections.tsv", manifest["output_sha256"]["selections.tsv"])
    refs = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            round_no, count = int(row["round"]), int(row["count"])
            if row["arm"] == "baseline" and round_no in ROUNDS:
                key = round_no, count
                require(key not in refs, f"{key}: 이전 순차 발급 중복")
                chosen = numbers(row["numbers"].split(",") if row["numbers"] else [], str(key))
                refs[key] = chosen, row["failure"]
    require(set(refs) == {(r, c) for r in ROUNDS for c in (5, 10)}, "이전 185회차 5장·10장 기록 누락")
    return refs


def phone_references(directory, contexts):
    source = Path(__file__).resolve().parents[1] / "phone-shortlist-study/load_archives.py"
    spec = importlib.util.spec_from_file_location("stage_archive_verification", source)
    archive = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(archive)
    user = directory if directory.name == "user" else directory / "user"
    refs = {}
    for ctx in contexts:
        if ctx["segment"] not in ("phone", "pending"):
            continue
        run_id = ctx["id"]
        require(run_id not in refs, f"{run_id}: 기기 조건 중복")
        body = archive.read_record(user / f"{run_id}.json.gz")
        proof = archive.read_record(user / f"{run_id}.committed.gz")
        stage, = body["models"]["user"]["stages"]
        require(body["userRunId"] == run_id and body["recordHash"] == proof["candidateHash"]
                and int(body["target"]) == ctx["round"] and stage["type"] == ctx["type"]
                and body["settings"] == ctx["settings"] and str(body["seed"]) == ctx["seed"],
                f"{run_id}: 기기 원본 설정·확정 기록 불일치")
        frozen = stage["generationContext"]
        require(frozen["comparisonNumber"] == ctx["comparison"]
                and frozen["excludedWinningNumbers"] == ctx["exclusions"] and frozen["otherNumbers"] == ctx["others"],
                f"{run_id}: 원본의 비교·제외·동반 번호 불일치")
        usage = Counter(n[-1] for n in ctx["others"])
        if "priorUses" in (stage.get("lastDigitSelection") or {}):
            require(stage["lastDigitSelection"]["priorUses"] == [usage[str(i)] for i in range(10)],
                    f"{run_id}: 동반 번호 끝자리 사용 횟수와 저장값 불일치")
        if stage.get("suffixComparison") is not None:
            require(set(stage["suffixComparison"]["priorSuffixes"]) == set(ctx["prior_suffixes"]),
                    f"{run_id}: 최근 끝 두 자리와 저장값 불일치")
        pool = numbers(stage["pool"], run_id)
        require(len(pool) == 250 and archive.indices_ok(stage["ranked"], 50)
                and archive.indices_ok(stage["selected"], 1) and stage["selected"][0] in stage["ranked"],
                f"{run_id}: 기기 원본 인덱스 불일치")
        refs[run_id] = pool, [pool[i] for i in stage["ranked"]], pool[stage["selected"][0]]
    require(len(refs) == 30, "휴대폰 원본 30건 누락")
    return refs


def compact_stage(stage, label):
    raw = numbers(stage["raw"], label)
    short = numbers(stage["short"], label)
    selected, failure, attempts = (stage[k] for k in ("selected", "failure", "attempts"))
    require(type(attempts) is int and 0 <= attempts <= 20_000 and isinstance(failure, str),
            f"{label}: 원본 시도 횟수·실패 상태 오류")
    require(len(raw) in (0, 250) and len(short) in (0, 50) and set(short) <= set(raw),
            f"{label}: 250개 원본과 50개 압축의 개수 또는 여섯 자리 포함관계 오류")
    require(attempts >= len(raw) and ((selected is None and failure) or (not failure and selected in short)),
            f"{label}: 최종 여섯 자리와 압축 후보 또는 실패 상태 불일치")
    return {"raw": sorted({n[-3:] for n in raw}), "short": sorted({n[-3:] for n in short}),
            "raw_hash": list_hash(raw), "short_hash": list_hash(short),
            "raw_count": len(raw), "short_count": len(short), "selected": selected,
            "attempts": attempts, "failure": failure}


def compact_sequence(row):
    label = f"{row['id']}/{row['method']}"
    picks = numbers(row["picks"], label)
    failure = row["failure"]
    require(isinstance(failure, str) and len(picks) <= 10 and bool(failure) == (len(picks) < 10),
            f"{label}: 순차 발급 수와 종료 상태 불일치")
    stages = row["stages"]
    require(set(stages) == (set(TYPES) if picks else {TYPES[0]}), f"{label}: 순차 후보 유형 누락")
    pools = {t: compact_stage(s, f"{label}/{t}") for t, s in stages.items()}
    for t, stage in stages.items():
        if stage["failure"]:
            require(stage["failure"] == failure, f"{label}/{t}: 원본과 발급 실패 사유 불일치")
    for i, n in enumerate(picks):
        t = TYPES[i % 2]
        require(n in stages[t]["short"], f"{label}: {i+1}번째 발급 여섯 자리 번호가 유형별 압축 후보에 없음")
        require(n[-2:] not in {v[-2:] for v in picks[max(0, i - 3):i]},
                f"{label}: {i+1}번째 발급이 최근 3개 끝 두 자리와 중복")
        if i:
            last = picks[i-1]
            require(n[-1] != last[-1] and sum(a != b for a, b in zip(n, last)) >= 3,
                    f"{label}: {i+1}번째 발급이 비교 상대 조건과 불일치")
    return {"id": row["id"], "segment": "sequence", "round": row["round"], "method": row["method"],
            "pools": pools, "picks": picks, "failure": failure}


def verify_and_normalize(full_rows, contexts, archive_dir, raw_dir, prior_sequence_dir):
    raw_refs = raw_references(Path(raw_dir))
    sequence_refs = sequence_references(Path(prior_sequence_dir))
    phone_refs = phone_references(Path(archive_dir), contexts)
    ids = set(phone_refs) | {f"history-{r}-{t}" for r in ROUNDS for t in TYPES}
    require(set(raw_refs) == {(run_id, m) for run_id in ids for m in METHODS}, "이전 두 방식의 400개 원본 누락")
    counters = Counter()
    compact = []
    seen = set()
    for row in full_rows:
        run_id, method, segment, r = (row[k] for k in ("id", "method", "segment", "round"))
        key = run_id, method
        require(key not in seen and method in METHODS and type(r) is int, f"{key}: 중복 또는 형식 오류")
        seen.add(key)
        if segment == "sequence":
            require(run_id == f"seq-{r}" and r in ROUNDS, f"{key}: 순차 발급 회차 오류")
            item = compact_sequence(row)
            if method == "baseline":
                for count in (5, 10):
                    picks, failure = sequence_refs[r, count]
                    require(item["picks"][:count] == picks and
                            (item["failure"] if len(item["picks"]) < count else "") == failure,
                            f"{r}회 {count}장: 기존 순차 발급 여섯 자리 순서·실패 상태 불일치")
                    counters[f"baseline_sequence_{count}"] += 1
            compact.append(item)
            continue

        require(key in raw_refs, f"{key}: 이전 원본에 없는 발급 조건")
        ref = raw_refs[key]
        require(all(row[f] == ref[f] for f in ("segment", "round", "type")), f"{key}: 이전 원본 식별 정보 불일치")
        item = compact_stage(row, str(key))
        for new, old in (("raw_hash", "pool_hash"), ("raw", "suffixes"), ("attempts", "attempts"), ("raw_count", "pool_size")):
            require(item[new] == ref[old], f"{key}: 이전 원본 {old} 불일치")
        counters[f"raw_reference_{method}"] += 1
        if method == "baseline" and run_id in phone_refs:
            expected = phone_refs[run_id]
            for field, values in zip(("raw", "short", "selected"), expected):
                require(row[field] == values, f"{run_id}: 기기 저장 {field} 순서 또는 값 불일치")
            counters["archived_phone_all_stages"] += 1
        item.update({f: row[f] for f in ("id", "segment", "round", "type", "method")})
        compact.append(item)
    expected_keys = set(raw_refs) | {(f"seq-{r}", m) for r in ROUNDS for m in METHODS}
    require(seen == expected_keys, "재생 결과 수와 계획된 단독·순차 발급 조건 불일치")
    return compact, dict(counters)
