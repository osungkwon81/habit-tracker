"""Measure general fifth-prize suffix survival through frozen raw, shortlist and final stages."""
from collections import defaultdict
import re
from statistics import mean


METHODS = ("baseline", "distinct250")
STAGES = ("raw", "short", "final")
TYPES = ("APPEARED", "COLD_MIX")


def suffix_set(values, limit, label):
    if not isinstance(values, list) or len(values) > limit or len(set(values)) != len(values):
        raise ValueError(f"{label}: 끝 세 자리 개수 또는 중복 오류")
    if any(not isinstance(n, str) or not re.fullmatch(r"[0-9]{3}", n) for n in values):
        raise ValueError(f"{label}: 끝 세 자리 형식 오류")
    return set(values)


def pool_stages(row, label):
    raw = suffix_set(row.get("raw", []), 250, label)
    short = suffix_set(row.get("short", []), 50, label)
    if not short <= raw:
        raise ValueError(f"{label}: 압축 후보가 원본에 없습니다.")
    return raw, short


def entry(round_no, raw, short, final, complete):
    return {"round": round_no, "raw": raw, "short": short, "final": final, "complete": complete}


def single(row):
    raw, short = pool_stages(row, row["id"])
    number = row.get("selected")
    final = set()
    if number:
        if not isinstance(number, str) or not re.fullmatch(r"[0-9]{6}", number) or number[-3:] not in short:
            raise ValueError(f"{row['id']}: 최종 선택 번호가 유효한 압축 후보가 아닙니다.")
        final.add(number[-3:])
    if row.get("failure") and final:
        raise ValueError(f"{row['id']}: 실패 상태와 최종 번호 불일치")
    return entry(row["round"], raw, short, final, bool(final))


def sequence(row, count):
    numbers = row["picks"]
    if not isinstance(numbers, list) or len(numbers) > 10 or len(numbers) != len(set(numbers)):
        raise ValueError("연속 발급 수 또는 번호 중복 오류")
    if any(not isinstance(n, str) or not re.fullmatch(r"[0-9]{6}", n) for n in numbers):
        raise ValueError("연속 발급 번호 형식 오류")
    if any(n[-2:] in {p[-2:] for p in numbers[max(0, i-3):i]} for i, n in enumerate(numbers)):
        raise ValueError("연속 발급의 최근 3개와 끝 두 자리 중복")
    if len(numbers) < 10 and not row.get("failure"):
        raise ValueError("연속 발급 미완료 사유 누락")
    if len(numbers) == 10 and row.get("failure"):
        raise ValueError("연속 발급 완료 상태에 실패 사유가 기록됐습니다.")
    pools = row["pools"]
    if set(pools) - set(TYPES):
        raise ValueError("연속 발급 후보의 생성 유형 오류")
    typed = {}
    for i, t in enumerate(TYPES):
        raw, short = pool_stages(pools.get(t) or {}, f"{row['round']} {t}")
        final = {n[-3:] for n in numbers[:count][i::2]}
        if not final <= short:
            raise ValueError(f"{row['round']}회 {t}: 해당 유형의 압축 목록과 최종 번호 불일치")
        typed[t] = entry(row["round"], raw, short, final, len(numbers) >= count)
    merged = {stage: typed[TYPES[0]][stage] | typed[TYPES[1]][stage] for stage in STAGES}
    return entry(row["round"], **merged, complete=len(numbers) >= count), typed


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def metrics(rows, wins=None):
    valid = [r for r in rows if r["complete"]]
    coverage = {stage: mean(len(r[stage]) for r in valid) if valid else None for stage in STAGES}
    result = {
        "attempted": len(rows), "completed": len(valid), "failures": len(rows) - len(valid),
        "rounds": len({r["round"] for r in rows}), "mean_distinct_suffixes": coverage,
        "fair_probability_percent": {stage: v / 10 if v is not None else None for stage, v in coverage.items()},
    }
    if wins is None:
        return result
    hits = {}
    hit_rounds = {}
    hit_rates = {}
    for stage in STAGES:
        by_round = defaultdict(list)
        for r in valid:
            by_round[r["round"]].append(wins[r["round"]] in r[stage])
        hits[stage] = sum(sum(values) for values in by_round.values())
        hit_rounds[stage] = sorted(r for r, values in by_round.items() if any(values))
        hit_rates[stage] = mean(mean(values) for values in by_round.values()) if by_round else None
    result.update(hits=hits, hit_rounds=hit_rounds, hit_fraction_equal_rounds=hit_rates,
                  retention_short_given_raw=ratio(hits["short"], hits["raw"]),
                  retention_final_given_short=ratio(hits["final"], hits["short"]),
                  funnel={"absent_from_raw": len(valid) - hits["raw"],
                          "lost_at_short": hits["raw"] - hits["short"],
                          "lost_at_final": hits["short"] - hits["final"], "final_hit": hits["final"]})
    return result


def compare(pairs, wins):
    both_valid = [(a, b) for a, b in pairs if a["complete"] and b["complete"]]
    result = {"paired": len(both_valid), "incomplete_pairs": len(pairs) - len(both_valid)}
    for stage in STAGES:
        result[stage] = {
            "changed_sets": sum(a[stage] != b[stage] for a, b in both_valid),
            "mean_distinct_gained": mean(len(b[stage] - a[stage]) for a, b in both_valid) if both_valid else None,
            "mean_distinct_lost": mean(len(a[stage] - b[stage]) for a, b in both_valid) if both_valid else None,
        }
        if wins is not None:
            outcomes = defaultdict(list)
            for a, b in both_valid:
                r = a["round"]
                outcomes[wins[r] in a[stage], wins[r] in b[stage]].append(r)
            result[stage].update(gain=len(outcomes[False, True]), loss=len(outcomes[True, False]),
                                 both=len(outcomes[True, True]), neither=len(outcomes[False, False]),
                                 gain_rounds=sorted(set(outcomes[False, True])), loss_rounds=sorted(set(outcomes[True, False])))
    if wins is not None:
        for shared, key in ((False, "fate_of_new_raw"), (True, "fate_of_shared_raw")):
            subset = [b for a, b in both_valid if (wins[a["round"]] in a["raw"]) == shared and wins[b["round"]] in b["raw"]]
            result[key] = {stage: sum(wins[r["round"]] in r[stage] for r in subset) for stage in STAGES}
    return result


def report(groups, wins):
    paired = []
    for pair in groups:
        if set(pair) != set(METHODS):
            raise ValueError("기준 또는 250종 방식 누락")
        a, b = (pair[m] for m in METHODS)
        if a["round"] != b["round"]:
            raise ValueError("짝비교 회차 불일치")
        paired.append((a, b))
    return {"methods": {m: metrics([g[m] for g in groups], wins) for m in METHODS},
            "paired": compare(paired, wins)}


def add(index, key, method, value):
    pair = index.setdefault(key, {})
    if method in pair:
        raise ValueError(f"{key} {method}: 중복 행")
    pair[method] = value


def score(rows, history):
    by_segment = {k: {} for k in ("phone", "historical", "pending")}
    sequences = {c: {} for c in (5, 10)}
    by_type = {c: {t: {} for t in TYPES} for c in sequences}
    for row in rows:
        method, segment, r = row["method"], row["segment"], row["round"]
        if method not in METHODS or type(r) is not int:
            raise ValueError("실험 방식 또는 회차 오류")
        if segment == "sequence":
            for count in sequences:
                merged, typed = sequence(row, count)
                add(sequences[count], r, method, merged)
                for t, item in typed.items():
                    add(by_type[count][t], r, method, item)
        elif segment in by_segment:
            add(by_segment[segment], (row["id"], r, row["type"]), method, single(row))
        else:
            raise ValueError(f"미등록 실험 구간 {segment}")
    wins = {r: n[-3:] for r, (_, n) in history.items() if re.fullmatch(r"[0-9]{6}", n)}
    expected = set(range(157, 342))
    if not set(range(157, 344)) <= wins.keys() or any(set(s) != expected for s in sequences.values()):
        raise ValueError("과거 회차·두 유형 연속 발급 기록 또는 일반 당첨번호가 누락됐습니다.")
    actual = by_segment["phone"]
    if sorted(r for _, r, _ in actual) != [342] * 5 + [343] * 23:
        raise ValueError("휴대폰 완료 원본 28건 누락")
    if sorted((r, t) for _, r, t in by_segment["pending"]) != [(344, t) for t in TYPES]:
        raise ValueError("344회 추첨 전 고정 원본 누락")
    if sorted((r, t) for _, r, t in by_segment["historical"]) != sorted((r, t) for r in expected for t in TYPES):
        raise ValueError("과거 단독 원본 회차 또는 유형 누락")
    segments = {}
    for s, groups in by_segment.items():
        for pair in groups.values():
            if set(pair) != set(METHODS):
                raise ValueError(f"{s}: 짝비교 누락")
            a, b = (pair[m] for m in METHODS)
            if a["complete"] and b["complete"] and not a["raw"] <= b["raw"]:
                raise ValueError(f"{s}: 동일 원본 조건의 250종 교체에서 기존 끝 세 자리 손실")
        segments[s] = report(list(groups.values()), None if s == "pending" else wins)
    batches = {}
    for c, groups in sequences.items():
        batch = report(list(groups.values()), wins)
        batch["by_source_type"] = {t: report(list(g.values()), wins) for t, g in by_type[c].items()}
        batches[str(c)] = batch
    return {"segments": segments, "sequence": batches}
