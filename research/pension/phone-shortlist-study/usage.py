"""Aggregate actual saved, control and purchase rows separately from archived selections."""
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


KST = ZoneInfo("Asia/Seoul")
FIRST_DRAW = datetime(2020, 5, 7, 19, 5, tzinfo=KST)


def before_draw(value, target):
    if not value:
        return None
    time = datetime.fromisoformat(value)
    if time.tzinfo is None:
        time = time.replace(tzinfo=KST)
    return time < FIRST_DRAW + timedelta(weeks=target - 1)


def valid_number(number):
    return isinstance(number, str) and len(number) == 6 and number.isascii() and number.isdigit()


def performance(pairs, draws):
    by_round = {}
    for target, number in pairs:
        if target not in draws or not valid_number(number):
            raise ValueError("완료 회차 및 유효한 여섯 자리 번호가 필요합니다.")
        stats = by_round.setdefault(target, {"rows": 0, "hit_rows": 0})
        stats["rows"] += 1
        stats["hit_rows"] += number[-3:] == draws[target][-3:]
    return {
        "rows": sum(v["rows"] for v in by_round.values()),
        "rounds": len(by_round),
        "hit_rows": sum(v["hit_rows"] for v in by_round.values()),
        "hit_rounds": sorted(r for r, v in by_round.items() if v["hit_rows"]),
        "by_round": dict(sorted(by_round.items())),
    }


def summarize_registrations(rows, draws):
    unknown = excluded = unverified = pending = hidden = 0
    completed = []
    for row in rows:
        target = row["target_round_no"]
        if target is None:
            unknown += 1
        elif not row["is_evaluation_target"]:
            excluded += 1
        elif not (before_draw(row["saved_at"], target) and before_draw(row["generated_at"], target)
                  and row["analysis_through_round"] == target - 1):
            unverified += 1
        elif target not in draws:
            pending += 1
        else:
            hidden += bool(row["is_hidden"])
            completed.append((target, row["winning_number"]))
    return {
        "total_rows": len(rows), "completed_pre_draw": performance(completed, draws),
        "hidden_in_completed": hidden, "eligible_awaiting_result": pending,
        "unknown_target": unknown, "excluded_by_evaluation_flag": excluded,
        "flagged_but_time_or_input_unverified": unverified,
    }


def summarize_purchases(rows, draws, saved):
    by_registration = {"pre_draw": [], "post_draw": [], "time_unknown": []}
    pending = missing_number = unknown_target = matched_id = unresolved_id = 0
    for row in rows:
        target, number = row["round_no"], row["pension_number"]
        if row["source_generation_number_id"] is not None:
            rec = saved.get(row["source_generation_number_id"])
            linked = rec is not None and (target, number) == (rec["target_round_no"], rec["winning_number"])
            matched_id += linked
            unresolved_id += not linked
        if not valid_number(number):
            missing_number += 1
        elif target is None:
            unknown_target += 1
        elif target not in draws:
            pending += 1
        else:
            early = before_draw(row["created_at"], target)
            bucket = "time_unknown" if early is None else ("pre_draw" if early else "post_draw")
            by_registration[bucket].append((target, number))
    return {
        "total_rows": len(rows),
        "completed_with_number": performance([x for group in by_registration.values() for x in group], draws),
        "by_app_registration_time": {key: performance(group, draws) for key, group in by_registration.items()},
        "pending_with_number": pending, "missing_six_digit_number": missing_number,
        "known_number_unknown_target": unknown_target,
        "source_id_matches_round_and_number": matched_id, "source_id_mismatches": unresolved_id,
    }


def archive_overlaps(records, saved, purchases):
    recs, bought = defaultdict(list), defaultdict(list)
    for row in saved.values():
        recs[row["target_round_no"], row["winning_number"]].append(row)
    for row in purchases:
        bought[row["round_no"], row["pension_number"]].append(row)
    counts = defaultdict(int)
    sets = defaultdict(set)
    for record in records:
        target = record["round"]
        if target not in (342, 343):
            continue
        number = record["pool"][record["selected_index"]]
        if not valid_number(number):
            raise ValueError("보존된 추천 번호 형식 오류")
        key = target, number
        matched = recs[key]
        same_type = [r for r in matched if r["generation_type"] == record["type"]]
        input_hash = record.get("input_data_hash") or record.get("generation_input_hash")
        same_hash = [r for r in same_type if input_hash and r["input_data_hash"] == input_hash]
        ordered = [r for r in same_hash if before_draw(r["saved_at"], target) and r["is_evaluation_target"]]
        purchase_rows = bought[key]
        matched_ids = {r["id"] for r in matched}
        linked = [p for p in purchase_rows if p["source_generation_number_id"] in matched_ids]
        counts["selected_runs"] += 1
        counts["runs_matching_saved_round_number"] += bool(matched)
        counts["runs_matching_saved_round_type_number"] += bool(same_type)
        counts["runs_with_available_archive_input_hash"] += bool(input_hash)
        counts["runs_matching_saved_round_type_number_hash"] += bool(same_hash)
        counts["runs_matching_pre_draw_saved_round_type_number_hash"] += bool(ordered)
        counts["runs_matching_purchase_round_number"] += bool(purchase_rows)
        counts["runs_with_purchase_linked_to_matching_saved_id"] += bool(linked)
        sets["distinct_selected_round_number"].add(key)
        sets["distinct_overlapping_saved_ids"].update(r["id"] for r in matched)
        sets["distinct_overlapping_purchase_ids"].update(p["id"] for p in purchase_rows)
        sets["distinct_overlapping_purchase_ids_with_matching_source_id"].update(p["id"] for p in linked)
    return {**counts, **{name: len(items) for name, items in sets.items()}}


def summarize_usage(domain: Path, archive_records: list[dict]) -> dict:
    def read(name):
        return json.loads((domain / (name + ".json")).read_text())
    history = read("draws")
    draws = {r["round_no"]: r["winning_number"] for r in history}
    if not draws or len(draws) != len(history) or any(not valid_number(n) for n in draws.values()):
        raise ValueError("휴대폰 연금 당첨 이력 누락·중복 또는 번호 오류")
    generations = read("recommendations")
    recs = {row["id"]: row for row in generations if not row["is_control"]}
    controls = [row for row in generations if row["is_control"]]
    purchases = read("purchases")
    return {
        "draw_history": {"rounds": len(draws), "first": min(draws), "last": max(draws),
                         "contiguous_from_first": len(draws) == max(draws) - min(draws) + 1},
        "saved_recommendations": summarize_registrations(recs.values(), draws),
        "uniform_controls": summarize_registrations(controls, draws),
        "registered_purchases": summarize_purchases(purchases, draws, recs),
        "archive_selection_overlap": archive_overlaps(archive_records, recs, purchases),
    }
