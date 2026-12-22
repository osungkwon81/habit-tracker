"""Score frozen pension selections against the ordinary winning suffix for each draw."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from math import comb
import re


ARMS = tuple(range(-1, 21))
ROUNDS = set(range(157, 342))
TYPES = ("APPEARED", "COLD_MIX")
STAGES = ("raw", "short", "final")
BITS = {f"{i:03}": 1 << i for i in range(1000)}
SIX = re.compile(r"[0-9]{6}")


@dataclass(frozen=True, slots=True)
class Observation:
    round: int
    raw: int
    short: int
    final: int
    complete: bool
    attempts: int


def require(ok, message):
    if not ok:
        raise ValueError(message)


def endings(nums, limit, label):
    require(isinstance(nums, list) and len(nums) <= limit, f"{label}: 후보 개수 오류")
    mask = 0
    for n in nums:
        bit = BITS.get(n)
        require(bit is not None and not mask & bit, f"{label}: 끝 세 자리 중복 또는 형식 오류")
        mask |= bit
    return mask


def pool(stage, label):
    raw = endings(stage["raw"], 250, label)
    short = endings(stage["short"], 50, label)
    require(not short & ~raw, f"{label}: 압축 후보가 원본에 없습니다")
    sel, fail, attempts = stage["selected"], stage["failure"], stage["attempts"]
    require(type(attempts) is int and 0 <= attempts <= 20_000 and isinstance(fail, str),
            f"{label}: 생성 시도 또는 실패 형식 오류")
    if fail:
        require(sel is None or sel == "", f"{label}: 실패한 선택 번호가 있습니다")
        return raw, short, 0, attempts
    require(isinstance(sel, str) and SIX.fullmatch(sel) and BITS[sel[-3:]] & short,
            f"{label}: 선택 번호가 압축 후보에 없습니다")
    return raw, short, BITS[sel[-3:]], attempts


def sequence(row, label):
    stages = row["pools"]
    require(isinstance(stages, dict) and set(stages) <= set(TYPES), f"{label}: 유형 오류")
    typed = {t: pool(s, label + "/" + t) for t, s in stages.items()}
    picks, fail = row["picks"], row["failure"]
    require(isinstance(picks, list) and len(picks) <= 10 and isinstance(fail, str)
            and bool(fail) == (len(picks) < 10), f"{label}: 연속 발급 개수와 실패 상태 불일치")
    require(all(isinstance(n, str) and SIX.fullmatch(n) for n in picks)
            and len(set(picks)) == len(picks), f"{label}: 연속 발급 번호 중복 또는 형식 오류")
    raw = short = attempts = 0
    for raw_mask, short_mask, _, cost in typed.values():
        raw |= raw_mask
        short |= short_mask
        attempts += cost
    final = 0
    after_five = 0
    for i, n in enumerate(picks):
        t = TYPES[i % 2]
        require(t in typed and BITS[n[-3:]] & typed[t][1], f"{label}: 유형별 압축 후보와 발급 불일치")
        require(all(prev[-2:] != n[-2:] for prev in picks[max(0, i-3):i]),
                f"{label}: 최근 3개 끝 두 자리 중복")
        final |= BITS[n[-3:]]
        if i < 5:
            after_five = final
    return {count: Observation(row["round"], raw, short, mask, len(picks) >= count, attempts)
            for count, mask in ((5, after_five), (10, final))}


@lru_cache(maxsize=None)
def cp_lower(k, n, tail):
    if k == 0:
        return 0.0
    # Solve Pr(Bin(n,p) >= k) = tail on [0,1].
    lo, hi = 0.0, 1.0
    coefficients = [comb(n, j) for j in range(k, n+1)]
    for _ in range(54):
        p = (lo + hi) / 2
        prob = sum(c * p ** j * (1-p) ** (n-j) for j, c in enumerate(coefficients, start=k))
        if prob > tail:
            hi = p
        else:
            lo = p
    return (lo + hi) / 2


def paired_interval(gains, losses, n, alpha):
    # Four simultaneous binomial tail bounds give a conservative interval for P(gain)-P(loss).
    tail = alpha / 4
    g_lo, l_lo = (cp_lower(k, n, tail) for k in (gains, losses))
    g_hi, l_hi = (1-cp_lower(n-k, n, tail) for k in (gains, losses))
    return [(g_lo-l_hi) * 100, (g_hi-l_lo) * 100]


def paired_test(pairs, winners):
    cells = Counter((bool(a.final & winners[a.round]), bool(b.final & winners[b.round]))
                    for a, b in pairs if a.complete and b.complete)
    g, l = cells[False, True], cells[True, False]
    n, d = sum(cells.values()), g + l
    p = min(1.0, 2 * sum(comb(d, j) for j in range(min(g, l)+1)) / 2**d)
    return {"paired": n, "incomplete_pairs": len(pairs) - n, "gained": g, "lost": l,
            "both": cells[True, True], "neither": cells[False, False],
            "difference_pp": 100 * (g - l) / n if n else None,
            "p_exact": p if n else None, "p_bonferroni20": min(1.0, 20*p) if n else None,
            "ci95_pp": paired_interval(g, l, n, .05) if n else None,
            "ci95_bonferroni20_pp": paired_interval(g, l, n, .05/20) if n else None}


def summary(pairs, winners):
    completed = [b for a, b in pairs if b.complete]
    paired = [(a, b) for a, b in pairs if a.complete and b.complete]
    size = len(completed)
    counts = {s: sum(getattr(b, s).bit_count() for b in completed) for s in STAGES}
    values = {
        "attempted": len(pairs), "rounds": len({b.round for a, b in pairs}), "completed": size,
        "failures": len(pairs)-size, "paired_complete": len(paired),
        "mean_raw_attempts": sum(b.attempts for _, b in pairs) / len(pairs),
        "mean_distinct_suffixes": {s: v / size if size else None for s, v in counts.items()},
        "fair_probability_percent": {s: v / (10 * size) if size else None for s, v in counts.items()},
        "changed_sets_vs_baseline": {s: sum(getattr(a, s) != getattr(b, s) for a, b in paired) for s in STAGES},
    }
    if winners is not None:
        new = [b for a, b in paired if not a.raw & winners[a.round] and b.raw & winners[b.round]]
        values["hits"] = {s: sum(bool(getattr(b, s) & winners[b.round]) for b in completed) for s in STAGES}
        values["fate_of_new_raw"] = {s: sum(bool(getattr(b, s) & winners[b.round]) for b in new) for s in STAGES}
        values["final_hit_rounds"] = sorted({b.round for b in completed if b.final & winners[b.round]})
    return values


def analyze(rows, history):
    """Accept compact selection rows, returning one arm-keyed report plus primary paired comparisons."""
    indexed = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        arm, segment, r = row["arm"], row["segment"], row["round"]
        require(type(arm) is int and arm in ARMS and type(r) is int, "실험 번호 또는 회차 오류")
        label = f"{segment}/{r}/{row['id']}/{arm}"
        if segment in ("sequence", "replicate"):
            require(r in ROUNDS, f"{label}: 연속 재생 회차 오류")
            items = {segment + str(n): (r, obs) for n, obs in sequence(row, label).items()}
        else:
            require(segment in ("historical", "phone", "pending") and row["type"] in TYPES, f"{label}: 발급 유형 오류")
            raw, short, final, attempts = pool(row, label)
            key = (r, row["type"]) if segment == "historical" else (r, row["id"], row["type"])
            items = {segment: (key, Observation(r, raw, short, final, bool(final), attempts))}
        for group, (key, obs) in items.items():
            dest = indexed[group][key]
            require(arm not in dest, f"{label}: 중복 행")
            dest[arm] = obs

    wins = {r: BITS[n[-3:]] for r, (_, n) in history.items() if isinstance(n, str) and SIX.fullmatch(n)}
    require(ROUNDS | {342,343} <= set(wins), "일반 당첨번호 누락")
    require(set(indexed["historical"]) == {(r,t) for r in ROUNDS for t in TYPES}, "단독 과거 370개 누락")
    require(Counter(k[0] for k in indexed["phone"]) == {342:5, 343:23}, "기기 완료 이력 28개 누락")
    require(sorted((k[0],k[2]) for k in indexed["pending"]) == [(344,t) for t in TYPES], "미추첨 기록 누락")
    for group in ("sequence5","sequence10","replicate5","replicate10"):
        require(set(indexed[group]) == ROUNDS, group + ": 독립 회차 185개 누락")
    expected = set(ARMS)
    for group, observations in indexed.items():
        for key, arms in observations.items():
            require(set(arms) == expected, f"{group}/{key}: 기준·후보 누락 {expected - set(arms)}")
    result, tests = {}, {}
    for arm in ARMS:
        record = {}
        for group, observations in indexed.items():
            pairs = [(methods[0], methods[arm]) for methods in observations.values()]
            record[group] = summary(pairs, None if group == "pending" else wins)
            if group == "phone":
                record["phone_by_round"] = {str(r): summary([(a,b) for a,b in pairs if b.round == r], wins)
                                           for r in (342,343)}
            if group in ("sequence5","sequence10"):
                count = group.removeprefix("sequence")
                record["early"+count] = summary([(a,b) for a,b in pairs if b.round <= 279], wins)
                record["late"+count] = summary([(a,b) for a,b in pairs if b.round >= 280], wins)
                if group == "sequence5" and arm > 0:
                    tests[str(arm)] = paired_test(pairs, wins)
        result[str(arm)] = record
    return {"methods": result, "primary_paired": tests}
