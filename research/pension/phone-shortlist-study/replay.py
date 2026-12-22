"""Compare shortlist changes with the same directly issued phone candidate pool and slot."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from load_archives import load_records
from policies import NAMES, select_lists
from score_study import score
from usage import summarize_usage


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(records):
    rows = []
    for record in records:
        previous = [r for r in records if r["round"] == record["round"] and r["type"] == record["type"]
                    and r["generation_input_hash"] == record["generation_input_hash"]
                    and r["settings_hash"] == record["settings_hash"] and r["completed"] < record["started"]]
        pool = record["pool"]
        final_seat = None if record["round_pool"] else record["ranked"].index(record["selected_index"])
        for name, indices in select_lists(record, previous).items():
            row = {"run_id": record["run_id"], "round": record["round"], "type": record["type"], "method": name,
                   "source_hash": record["candidate_hash"], "settings_hash": record["settings_hash"],
                   "prior_count": len(previous), "shortlist_suffixes": [pool[i][-3:] for i in indices],
                   "final_seat": final_seat}
            if final_seat is not None and name == "baseline" and indices[final_seat] != record["selected_index"]:
                raise ValueError("기존 발급 선택 좌석 재현 불일치")
            rows.append(row)
    if len(rows) != len(records) * (1 + len(NAMES)):
        raise ValueError("사전 고정 목록 수 불일치")
    return rows


def run(archive, domain, output):
    here = Path(__file__).resolve().parent
    output.mkdir(parents=True, exist_ok=True)
    fixed = output / "frozen-shortlists.jsonl"
    results = output / "results.json"
    if fixed.exists() or results.exists():
        raise FileExistsError("기존 연구를 보존하려면 다른 출력 경로를 지정하세요.")
    sources = {p.name: digest(p) for p in (here / name for name in
               ("plan.json", "load_archives.py", "policies.py", "score_study.py", "usage.py", "replay.py"))}
    db_hashes = {name: digest(domain / name) for name in ("draws.json", "recommendations.json", "purchases.json")}
    history = json.loads((domain / "draws.json").read_text())
    draws = {d["round_no"]: d for d in history}
    if len(history) != 343 or set(draws) != set(range(1, 344)):
        raise ValueError("이 연구에는 1~343회가 보존된 기기 스냅샷이 필요합니다.")
    records = load_records(archive, draws)
    counts = Counter(r["round"] for r in records)
    if counts != {342: 5, 343: 23, 344: 2} or any(r["round_pool"] != (r["round"] == 344) for r in records):
        raise ValueError("직접 생성 및 유형 고정 원본이 연구 당시 자료와 다릅니다.")
    with fixed.open("x", encoding="utf-8") as stream:
        for row in freeze(records):
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    frozen_at = datetime.now(ZoneInfo("Asia/Seoul")).isoformat()
    snapshot = [json.loads(line) for line in fixed.read_text().splitlines()]
    result = {"fixed_at_seoul": frozen_at, "frozen_sha256": digest(fixed), "experiment_sha256": sources,
              "pension_extract_sha256": db_hashes, "device": "SM-S928N", "actual_user_pool_counts": counts,
              "study": score(snapshot, records, draws), "usage": summarize_usage(domain, records)}
    prior_extension = here.parent / "157-343-signal-check/additional-draws.tsv"
    with prior_extension.open(newline="") as stream:
        external = {int(row["round"]): (int(row["group"]), row["number"])
                    for row in csv.DictReader(stream, delimiter="\t")}
    if set(external) != set(range(329, 344)):
        raise ValueError("이전 연구의 추가 15회차 자료가 불완전합니다.")
    result["previous_extension_comparison"] = {
        "rounds": len(external), "source_sha256": digest(prior_extension),
        "different_rounds": [r for r, pair in external.items()
                             if pair != (draws[r]["group_no"], draws[r]["winning_number"])]}
    with results.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print("확정한 원본 수", dict(counts), "방식별 목록 수", len(snapshot))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("pension_domain_extract", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    run(args.archive, args.pension_domain_extract, args.output)
