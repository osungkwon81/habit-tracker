"""Assemble pre-draw context for original phone pools and independent historical replays."""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import re


PREVIOUS = Path(__file__).resolve().parents[1] / "phone-shortlist-study"
SPEC = importlib.util.spec_from_file_location("phone_archive_validation", PREVIOUS / "load_archives.py")
archive_validation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archive_validation)


def archived_context(record, user):
    run_id = record["run_id"]
    body = archive_validation.read_record(user / f"{run_id}.json.gz")
    settings = json.loads(body["settings"])
    stage, = body["models"]["user"]["stages"]
    context = stage["generationContext"]
    # v3 did not store a separate allGroups field; the mode is encoded by its implementation ID.
    if (body["recordHash"] != record["candidate_hash"]
            or settings["implementationId"] != "pension-individual-soft-last-digit-v3"
            or settings["purchaseGroups"] != [1, 2, 3, 4, 5] or context["comparisonGroupNo"] is not None
            or ("allGroups" in stage and stage["allGroups"] is not True)
            or settings["lastDigitPolicy"] != "all_digits_positive_weight_v1"
            or settings["candidatePipeline"] is not True or settings["maxAttempts"] != 20_000
            or settings["appearedLastDigitCandidateCount"] != 3
            or settings["candidatePipelineId"] not in ("pension-250-50-1-weighted-v3", "pension-250-50-1-distinct-suffix-v5")):
        raise ValueError(f"지원하는 원본 생성 설정과 일치하지 않습니다: {run_id}")
    strength = float(settings.get("lastDigitStrength", 1.0))
    exclusions = context["excludedWinningNumbers"]
    comparison = context["comparisonNumber"]
    if (strength not in (0.5, 1.0) or not isinstance(exclusions, list)
            or any(not re.fullmatch("[0-9]{6}", n) for n in exclusions)
            or (comparison is not None and not re.fullmatch("[0-9]{6}", comparison))):
        raise ValueError(f"생성 후보의 가중치·제외·동반 번호 오류: {run_id}")
    return {"id": run_id, "segment": "pending" if record["round"] == 344 else "phone",
            "round": record["round"], "type": record["type"], "seed": str(record["seed"]),
            "comparison": comparison, "exclusions": exclusions, "strength": strength,
            "settings": body["settings"], "expected": record["pool"]}


def build(phone_archive: Path, pension_domain: Path) -> tuple[dict[int, tuple[int, str]], list[dict]]:
    rows = json.loads((pension_domain / "draws.json").read_text())
    draws = {row["round_no"]: row for row in rows}
    if len(rows) != 343 or set(draws) != set(range(1, 344)):
        raise ValueError("실험은 실제 기기에서 확인한 연속 1~343회 이력을 사용합니다.")
    history = {r: (d["group_no"], d["winning_number"]) for r, d in draws.items()}
    if any(g not in range(1, 6) or not re.fullmatch("[0-9]{6}", n) for g, n in history.values()):
        raise ValueError("당첨 이력의 조 또는 여섯 자리 번호 오류")
    records = archive_validation.load_records(phone_archive, draws)
    if Counter(r["round"] for r in records) != {342: 5, 343: 23, 344: 2}:
        raise ValueError("30개 휴대폰 원본의 회차별 수와 일치하지 않습니다.")
    with (PREVIOUS / "frozen-shortlists.jsonl").open() as f:
        baseline = {r["run_id"]: r["source_hash"] for r in map(json.loads, f) if r["method"] == "baseline"}
    if {r["run_id"]: r["candidate_hash"] for r in records} != baseline:
        raise ValueError("이전 실험에서 확인한 휴대폰 원본과 해시가 다릅니다.")
    user = phone_archive if phone_archive.name == "user" else phone_archive / "user"
    contexts = [archived_context(record, user) for record in records]
    for r in range(157, 342):
        base = 0x145B2 + r * 1000003
        for index, kind in enumerate(("APPEARED", "COLD_MIX"), start=1):
            contexts.append({"id": f"history-{r}-{kind}", "segment": "historical", "round": r,
                             "type": kind, "seed": str(base * 32 + index), "comparison": None,
                             "exclusions": [], "strength": 1.0, "expected": None})
    return history, contexts
