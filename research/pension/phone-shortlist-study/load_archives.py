"""Validate the phone's committed user candidate pools before inspecting any target outcome."""
import gzip
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sorted_object(pairs):
    keys = [key for key, _ in pairs]
    if keys != sorted(set(keys)):
        raise ValueError("후보 원본 JSON 키 중복 또는 정렬 오류")
    return dict(pairs)


def read_record(path):
    data = gzip.decompress(path.read_bytes())
    record = json.loads(data, object_pairs_hook=sorted_object)
    saved = record.get("recordHash", "")
    if not re.fullmatch(r"[a-f0-9]{64}", saved):
        raise ValueError(f"{path.name} 기록 해시 형식 오류")
    # Use the exact JSON bytes written by the app, including Java floating point spellings.
    key = b'"recordHash":"' + saved.encode("ascii") + b'"'
    if data.count(key) != 1:
        raise ValueError(f"{path.name} 기록 해시 필드가 모호합니다")
    if key + b"," in data:
        body = data.replace(key + b",", b"", 1)
    else:
        body = data.replace(b"," + key, b"", 1)
    if sha(body) != saved:
        raise ValueError(f"{path.name} 기록 해시 불일치")
    return record


def check_snapshot(record, draws_by_round, started):
    target = record["target"]
    snapshot = record["input"]
    history = snapshot["draws"]
    if [d["roundNo"] for d in history] != list(range(target - 1, 0, -1)):
        raise ValueError("당첨 이력 회차 범위 또는 순서 불일치")
    for d in history:
        stored = draws_by_round[d["roundNo"]]
        group = stored.get("group_no", stored.get("group", stored.get("groupNo")))
        number = stored.get("winning_number", stored.get("number", stored.get("winningNumber")))
        if d["groupNo"] != int(group) or d["winningNumber"] != number:
            raise ValueError(f"연금 DB의 {d['roundNo']}회 일반 당첨번호·조 불일치")
        if d.get("collectedAt") and datetime.fromisoformat(d["collectedAt"]) > started:
            raise ValueError(f"{d['roundNo']}회 스냅샷의 입력 수집이 생성 후입니다")
    canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if sha(canonical) != record["inputHash"]:
        raise ValueError("후보 입력 스냅샷 해시 불일치")
    text = "|".join(f"{d['roundNo']}:{d['groupNo']}:{d['winningNumber']}:{d['bonusNumber'] or ''}" for d in reversed(history))
    if sha(text.encode()) != record["generationInputHash"]:
        raise ValueError("생성기에 전달한 입력 해시 불일치")


def indices_ok(indices, size):
    return (isinstance(indices, list) and len(indices) == size
            and all(type(i) is int and 0 <= i < 250 for i in indices) and len(set(indices)) == size)


def load_one(user, run_id, draws_by_round):
    body = read_record(user / (run_id + ".json.gz"))
    proof = read_record(user / (run_id + ".committed.gz"))
    target = body["target"]
    if (body["product"] != "PENSION_720" or body["userRunId"] != run_id
            or run_id.split("-", 1)[0] != str(target) or body["recordHash"] != proof["candidateHash"]):
        raise ValueError("직접 생성 기록 식별자 또는 확정 해시 불일치")
    started = datetime.fromisoformat(body["startedAt"])
    created = datetime.fromisoformat(body["createdAt"])
    completed = datetime.fromisoformat(proof["completedAt"])
    deadline = datetime(2020, 5, 7, 19, 5) + timedelta(weeks=target - 1)
    if (body["preDraw"] is not True or proof["preDraw"] is not True or
            not started <= created <= completed < deadline):
        raise ValueError("사전 확정 플래그 또는 한국 추첨 시각 조건 불충족")
    check_snapshot(body, draws_by_round, started)
    model = body["models"]["user"]
    stage, = model["stages"]
    pool, order, ranked, selected = (stage[key] for key in ("pool", "order", "ranked", "selected"))
    if (not isinstance(pool, list) or len(pool) != 250 or len(set(pool)) != 250
            or any(not re.fullmatch(r"[0-9]{6}", n) for n in pool)
            or not indices_ok(order, 250) or not indices_ok(ranked, 50)
            or not indices_ok(selected, 1) or selected[0] not in ranked):
        raise ValueError("원본·순위·압축·선택 인덱스 불일치")
    settings = json.loads(body["settings"])
    source_names = {"APPEARED": "출현형 추천 1", "COLD_MIX": "미출현 혼합형 추천 1"}
    if (source_names.get(stage["type"]) != body["source"]
            or settings.get("candidatePoolPerType") != 250 or settings.get("finalistsPerType") != 50
            or not body["seed"] == model["seed"] == str(stage["generationContext"]["seed"])):
        raise ValueError("생성 유형·설정·시드 불일치")
    return {
        "run_id": run_id, "round": target, "type": stage["type"], "pool": pool, "ranked": ranked,
        "order": order, "selected_index": selected[0],
        "started": started.isoformat(timespec="microseconds"), "completed": completed.isoformat(timespec="microseconds"),
        "round_pool": settings.get("roundPool") == "pension-round-pool-v1",
        "candidate_hash": body["recordHash"], "generation_input_hash": body["generationInputHash"],
        "settings_hash": sha(body["settings"].encode()), "seed": body["seed"],
    }


def load_records(archive_root: Path, draws_by_round: dict[int, dict]) -> list[dict]:
    user = archive_root if archive_root.name == "user" else archive_root / "user"
    if not user.is_dir():
        raise FileNotFoundError(user)
    ids = {p.name.removesuffix(".json.gz") for p in user.glob("*.json.gz")}
    commits = {p.name.removesuffix(".committed.gz") for p in user.glob("*.committed.gz")}
    if not ids or ids != commits:
        raise ValueError(f"직접 생성 원본과 확정 증빙의 대응 오류: {sorted(ids ^ commits)}")
    result = []
    for run_id in sorted(ids):
        try:
            result.append(load_one(user, run_id, draws_by_round))
        except (ValueError, KeyError, TypeError, IndexError) as err:
            raise ValueError(f"직접 생성 기록 {run_id}: {err}") from err
    return sorted(result, key=lambda row: (row["round"], row["started"], row["run_id"]))
