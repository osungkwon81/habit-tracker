"""Evaluate frozen raw pools independently for phone records, replay and pending draws."""
from collections import defaultdict
from re import fullmatch
from statistics import mean

from methods import NAMES


def checked_rows(rows):
    groups = defaultdict(dict)
    segments = {"historical", "phone", "pending"}
    for row in rows:
        segment, run_id, method = row["segment"], row["id"], row["method"]
        if segment not in segments or method not in NAMES or not run_id:
            raise ValueError(f"원본 실험 식별자 오류 {(segment, run_id, method)}")
        group = groups[segment, run_id]
        if method in group:
            raise ValueError(f"방식 중복 {(segment, run_id, method)}")
        size, suffixes = row["pool_size"], row["suffixes"]
        if (type(size) is not int or size not in (0, 250) or type(row["round"]) is not int
                or row["round"] <= 0 or not row["type"] or type(row["target_met"]) is not bool
                or type(row["attempts"]) is not int or not 1 <= row["attempts"] <= 20000
                or type(row["fallback_count"]) is not int or not 0 <= row["fallback_count"] <= size
                or not isinstance(suffixes, list) or any(not fullmatch(r"[0-9]{3}", s) for s in suffixes)
                or suffixes != sorted(set(suffixes)) or len(suffixes) > size
                or bool(size) != bool(suffixes) or (not size and row["target_met"])
                or not fullmatch(r"[a-f0-9]{64}", row["pool_hash"])):
            raise ValueError(f"보존한 원본/상태 형식 오류 {(segment, run_id, method)}")
        group[method] = row
    for key, group in groups.items():
        if set(group) != set(NAMES) or len({(r["round"], r["type"], r["pool_size"]) for r in group.values()}) != 1:
            raise ValueError(f"짝비교 회차·유형·원본 수 오류 {key}")
        base = set(group["baseline"]["suffixes"])
        for name in ("min225", "extra25", "extra50", "distinct250"):
            if not base.issubset(group[name]["suffixes"]):
                raise ValueError(f"{key} {name}의 기존 끝 세 자리 손실")
    return groups


def metrics(groups, method, wins):
    rows = [g[method] for g in groups]
    valid = [g for g in groups if g[method]["pool_size"] == 250]
    sizes = [len(g[method]["suffixes"]) for g in valid]
    per_round = defaultdict(list)
    for g, size in zip(valid, sizes):
        per_round[g[method]["round"]].append(size)
    attempts = sum(r["attempts"] for r in rows)
    base_attempts = sum(g["baseline"]["attempts"] for g in groups)
    result = {
        "completed": len(sizes), "failures": len(rows) - len(sizes),
        "mean_distinct3": mean(sizes) if sizes else None,
        "min_distinct3": min(sizes, default=None), "max_distinct3": max(sizes, default=None),
        "mean_distinct3_equal_rounds": mean(mean(v) for v in per_round.values()) if per_round else None,
        "mean_fair_probability_percent": mean(sizes) / 10 if sizes else None,
        "full_250_suffix_pools": sizes.count(250),
        "target_met_pools": sum(r["target_met"] for r in rows),
        "mean_attempts": attempts / len(rows) if rows else None,
        "attempt_change_percent_vs_baseline": 100 * (attempts / base_attempts - 1) if base_attempts else None,
        "fallback_pools": sum(r["fallback_count"] > 0 for r in rows),
        "fallback_numbers": sum(r["fallback_count"] for r in rows),
        "hit_pools": None, "hit_rounds": None, "paired_gain_pools": None, "paired_loss_pools": None,
    }
    if wins is not None:
        hits, gained, lost = [], 0, 0
        for g in valid:
            row = g[method]
            r = row["round"]
            old = wins[r] in g["baseline"]["suffixes"]
            new = wins[r] in row["suffixes"]
            if new:
                hits.append(r)
            gained += new and not old
            lost += old and not new
        result.update(hit_pools=len(hits), hit_rounds=sorted(set(hits)), paired_gain_pools=gained,
                      paired_loss_pools=lost)
    return result


def score(frozen_rows: list[dict], history: dict[int, tuple[int, str]]) -> dict:
    groups = checked_rows(frozen_rows)
    summary = {}
    for segment in ("historical", "phone", "pending"):
        series = [g for (name, _), g in groups.items() if name == segment]
        rounds = sorted({g["baseline"]["round"] for g in series})
        by_type = defaultdict(list)
        for g in series:
            by_type[g["baseline"]["type"]].append(g)
        wins = None
        if segment != "pending":
            wins = {}
            for r in rounds:
                number = history[r][1]
                if not fullmatch(r"[0-9]{6}", number):
                    raise ValueError(f"{r}회 일반 당첨번호 형식 오류")
                wins[r] = number[-3:]
        summary[segment] = {
            "pool_contexts": len(series), "rounds": rounds,
            "methods": {m: metrics(series, m, wins) for m in NAMES},
            "by_type": {t: {m: metrics(gs, m, wins) for m in NAMES} for t, gs in by_type.items()},
        }
        if segment == "pending":
            summary[segment]["preview"] = [
                {"id": g["baseline"]["id"], "round": g["baseline"]["round"], "type": g["baseline"]["type"],
                 "methods": {m: {"pool_size": g[m]["pool_size"], "distinct3": len(g[m]["suffixes"]),
                                 "attempts": g[m]["attempts"], "pool_hash": g[m]["pool_hash"]} for m in NAMES}}
                for g in series]
    return {"segments": summary}
