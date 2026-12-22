"""Evaluate frozen shortlist substitutions; treat draws, not issuance runs, as independent."""
from collections import Counter, defaultdict
from math import comb
from statistics import mean

from policies import NAMES


def inclusion_probability(size, matches, seats):
    if not matches or not seats:
        return 0.0
    if seats > size - matches:
        return 1.0
    return 1 - comb(size - matches, seats) / comb(size, seats)


def archive_bounds(pool, baseline, winning, final_seat):
    groups = defaultdict(Counter)
    for number in pool:
        groups[number[-2:]][number[-3:]] += 1
    quotas = Counter(s[-2:] for s in baseline)
    maximum = 0
    expected_distinct = 0.0
    for ending, seats in quotas.items():
        members = groups[ending]
        total = sum(members.values())
        if seats > total:
            raise ValueError("원본 수보다 많은 압축 좌석")
        maximum += min(seats, len(members))
        expected_distinct += sum(inclusion_probability(total, k, seats) for k in members.values())
    group = groups.get(winning[-2:], {})
    hits = group.get(winning, 0)
    quota = quotas[winning[-2:]]
    return {
        "raw": hits > 0, "can_retain": hits > 0 and quota > 0,
        "can_finish": final_seat is not None and hits > 0 and baseline[final_seat][-2:] == winning[-2:],
        "maximum": maximum, "expected_distinct": expected_distinct,
        "expected_retain": inclusion_probability(sum(group.values()), hits, quota),
    }


def describe(items):
    n = len(items)
    raw = sum(i["raw"] for i in items)
    retained = sum(i["retained"] for i in items)
    final = sum(i["final"] is True for i in items)
    by_draw = defaultdict(list)
    for i in items:
        by_draw[i["round"]].append(i)
    def event_rounds(key):
        return sorted(r for r, group in by_draw.items() if any(i[key] for i in group))

    stages = {
        "absent_from_raw": n - raw, "lost_at_shortlist": raw - retained,
        "lost_at_final": sum(i["retained"] and i["final"] is False for i in items),
        "retained_final_unavailable": sum(i["retained"] and i["final"] is None for i in items),
        "final_hit": final,
    }
    if sum(stages.values()) != n:
        raise ValueError("단계별 집계 오류")
    return {
        "runs": n, "draws": len(by_draw), "with_prior": sum(i["with_prior"] for i in items),
        "raw_present": raw, "raw_hit_rounds": event_rounds("raw"),
        "retained": retained, "retained_rounds": event_rounds("retained"),
        "retention_given_raw": retained / raw if raw else None,
        "retention_given_raw_equal_draws": mean(
            sum(i["retained"] for i in group) / sum(i["raw"] for i in group)
            for group in by_draw.values() if any(i["raw"] for i in group)
        ) if raw else None,
        "final_evaluable": sum(i["final"] is not None for i in items),
        "final_hits": final, "final_hit_rounds": event_rounds("final"),
        "changed_shortlist_sets": sum(i["changed_set"] for i in items),
        "changed_final_suffixes": sum(i["changed_final"] for i in items),
        "short_gain": sum(i["retained"] and not i["baseline_retained"] for i in items),
        "short_loss": sum(i["baseline_retained"] and not i["retained"] for i in items),
        "final_gain": sum(i["final"] is True and i["baseline_final"] is False for i in items),
        "final_loss": sum(i["baseline_final"] is True and i["final"] is False for i in items),
        "stages": stages,
        "mean_distinct3": mean(i["distinct"] for i in items) if n else None,
        "mean_distinct3_equal_draws": mean(mean(i["distinct"] for i in group)
                                           for group in by_draw.values()) if n else None,
        "max_distinct3_mean": mean(i["maximum"] for i in items) if n else None,
        "max_distinct3_mean_equal_draws": mean(mean(i["maximum"] for i in group)
                                               for group in by_draw.values()) if n else None,
        "raw_hit_with_suffix2_seat": sum(i["can_retain"] for i in items),
        "raw_hit_without_suffix2_seat": sum(i["raw"] and not i["can_retain"] for i in items),
        "raw_hit_eligible_at_final_fixed_seat": sum(i["can_finish"] for i in items),
        "expected_retained_uniform_seats": sum(i["expected_retain"] for i in items),
        "expected_distinct3_uniform_seats_mean": mean(i["expected_distinct"] for i in items) if n else None,
    }


def score(frozen: list[dict], records: list[dict], draws: dict[int, dict]) -> dict:
    methods = ("baseline", *NAMES)
    actual = {r["run_id"]: r for r in records}
    rows = {(r["run_id"], r["method"]): r for r in frozen}
    if len(actual) != len(records) or len(rows) != len(frozen) or set(rows) != {(r, m) for r in actual for m in methods}:
        raise ValueError("고정한 발급 원본 또는 방식 누락·중복")
    observed = defaultdict(list)
    pending = set()
    for key, record in actual.items():
        target = record["round"]
        baseline = [record["pool"][i][-3:] for i in record["ranked"]]
        ref = rows[key, "baseline"]
        seat = ref["final_seat"]
        if baseline != list(ref["shortlist_suffixes"]) or (
                seat is not None and (not isinstance(seat, int) or not 0 <= seat < 50
                                      or record["ranked"][seat] != record["selected_index"])):
            raise ValueError(f"{key} 실제 압축 또는 선택 좌석 불일치")
        if target not in draws:
            pending.add(target)
            continue
        draw = draws[target]
        number = next((draw[name] for name in ("winning_number", "winningNumber", "number") if name in draw), None)
        if not isinstance(number, str) or len(number) != 6 or not number.isascii() or not number.isdigit():
            raise ValueError(f"{target} 일반 당첨번호 형식 오류")
        winning = number[-3:]
        bounds = archive_bounds(record["pool"], baseline, winning, seat)
        for method in methods:
            r = rows[key, method]
            short = r["shortlist_suffixes"]
            if (r["round"] != target or r["type"] != record["type"] or r["final_seat"] != seat
                    or len(short) != 50 or any(a[-2:] != b[-2:] for a, b in zip(short, baseline))):
                raise ValueError(f"{key} {method} 좌석 정보 불일치")
            kept = winning in short
            distinct = len(set(short))
            final = short[seat] == winning if seat is not None else None
            if ((kept and not bounds["can_retain"]) or (final and not bounds["can_finish"])
                    or distinct > bounds["maximum"]):
                raise ValueError(f"{key} {method} 원본·좌석 가능 범위 초과")
            observed[method].append({
                **bounds, "round": target, "retained": kept, "final": final, "distinct": distinct,
                "baseline_retained": winning in baseline,
                "baseline_final": baseline[seat] == winning if seat is not None else None,
                "changed_set": set(short) != set(baseline),
                "changed_final": seat is not None and short[seat] != baseline[seat],
                "with_prior": r["prior_count"] > 0,
            })
    resolved = sorted({i["round"] for i in observed["baseline"]})
    return {"resolved_rounds": resolved, "pending_rounds": sorted(pending),
            "rounds": {str(r): {m: describe([i for i in observed[m] if i["round"] == r])
                                for m in methods} for r in resolved},
            "summary": {m: describe(observed[m]) for m in methods}}
