"""Compare frozen follow-up selections against their respective reference models."""
import csv
import json
from math import comb
from pathlib import Path
from statistics import mean


ROUNDS = range(157, 329)
COUNTS = (5, 10)
GROUPS = {
    "baseline": ("transition", "pair_lift", "batch_spread", "shuffle_hundreds", "cold_first"),
    "all_tens": ("tens_missing_weight", "tens_seen_weight", "tens_last_weight", "fifth_middle", "fifth_spread"),
}
REFERENCES = ("baseline", "all_tens", "uniform")
TEST_COUNT = sum(map(len, GROUPS.values()))
ARMS = (*REFERENCES, *(arm for group in GROUPS.values() for arm in group))


def six_digits(value):
    if len(value) != 6 or not value.isascii() or not value.isdecimal():
        raise ValueError(f"6자리 번호 형식 오류 {value!r}")
    return value


def read_selections(path):
    rows = {}
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["round", "count", "arm", "numbers", "failure"]:
            raise ValueError(f"당첨 결과와 분리된 번호 파일 형식이 필요합니다 {path}")
        for line in reader:
            key = int(line["round"]), int(line["count"]), line["arm"]
            if key in rows or None in line or None in line.values():
                raise ValueError(f"발급 행 중복 또는 형식 오류 {key}")
            picks = tuple(six_digits(n) for n in line["numbers"].split(",")) if line["numbers"] else ()
            if len(set(picks)) != len(picks) or len(picks) > key[1] or bool(line["failure"]) != (len(picks) < key[1]):
                raise ValueError(f"번호 중복·발급 수·완료 상태 오류 {key}")
            rows[key] = (picks, line["failure"])
    return rows


def paired_metrics(rows, suffixes, hit_rounds, count, baseline, arm):
    paired = [r for r in ROUNDS if not rows[r, count, baseline][1] and not rows[r, count, arm][1]]
    first = set(hit_rounds[baseline]).intersection(paired)
    second = set(hit_rounds[arm]).intersection(paired)
    lost = sorted(first - second)
    gained = sorted(second - first)
    comparisons = [(suffixes[r, count, baseline], suffixes[r, count, arm]) for r in paired]
    result = {
        "reference": baseline,
        "paired": len(paired),
        "changed_three_digit_suffix_sets": sum(ref != new for ref, new in comparisons),
        "changed_six_digit_sets": sum(set(rows[r, count, baseline][0]) != set(rows[r, count, arm][0]) for r in paired),
        "mean_replaced_reference_suffixes": mean(len(ref - new) for ref, new in comparisons) if paired else None,
        "mean_new_candidate_suffixes": mean(len(new - ref) for ref, new in comparisons) if paired else None,
        "both_hit_rounds": sorted(first & second),
        "reference_only_hit_rounds": lost,
        "candidate_only_hit_rounds": gained,
        "neither_count": len(paired) - len(first | second),
        "observed_delta_hits": len(gained) - len(lost),
        "observed_delta_percentage_points": 100 * (len(gained) - len(lost)) / len(paired) if paired else None,
    }
    if count == 5:
        discordant = len(lost) + len(gained)
        tail = sum(comb(discordant, k) for k in range(min(len(lost), len(gained)) + 1)) / 2 ** discordant
        exact = min(1.0, 2 * tail)
        result["exploratory_exact_mcnemar_two_sided_p"] = exact
        result["exploratory_bonferroni_ten_p"] = min(1.0, TEST_COUNT * exact)
    return result


def analyze(selections: Path, draws: dict[int, str], prior_selections: Path, prior_results: Path):
    rows = read_selections(selections)
    prior = read_selections(prior_selections)
    previous = json.loads(prior_results.read_text(encoding="utf-8"))["counts"]
    keys = {(r, c, a) for r in ROUNDS for c in COUNTS for a in ARMS}
    if set(rows) != keys:
        raise ValueError("계획한 회차·규모·방식과 발급 행이 다릅니다")
    wins = {r: six_digits(draws[r])[-3:] for r in ROUNDS}
    suffixes = {}
    for (r, c, a), (picks, failure) in rows.items():
        if a in REFERENCES and (picks, failure) != prior[r, c, a]:
            raise ValueError(f"이전 기준 번호·실패 기록 재현 오류 {r} {c} {a}")
        if c == 10 and picks[:5] != rows[r, 5, a][0]:
            raise ValueError(f"5번호·10번호 앞부분 불일치 {r} {a}")
        if a != "uniform":
            for i, number in enumerate(picks):
                if any(number[-2:] == n[-2:] for n in picks[max(0, i - 3):i]):
                    raise ValueError(f"최근 3번호의 끝 두 자리 중복 {r} {a} {number}")
        if a in ("fifth_middle", "fifth_spread"):
            reference = rows[r, c, "all_tens"][0]
            if picks[:4] != reference[:4] or (len(picks) >= 5 and len(reference) >= 5 and picks[4][-1] != reference[4][-1]):
                raise ValueError(f"다섯 번째 번호 변경 범위 초과 {r} {a}")
        suffixes[r, c, a] = {n[-3:] for n in picks}

    counts = {}
    for c in COUNTS:
        arms, hit_rounds = {}, {}
        for a in ARMS:
            valid = [r for r in ROUNDS if not rows[r, c, a][1]]
            hits = [r for r in valid if wins[r] in suffixes[r, c, a]]
            hit_rounds[a] = hits
            arms[a] = {
                "completed": len(valid), "failures": len(ROUNDS) - len(valid),
                "observed_hits": len(hits), "hit_rounds": hits,
                "observed_rate_percent": 100 * len(hits) / len(valid) if valid else None,
                "fair_mean_probability_percent": mean(len(suffixes[r, c, a]) / 10 for r in valid) if valid else None,
            }
            if a in REFERENCES:
                old = previous[str(c)]["arms"][a]
                if any(arms[a][k] != old[k] for k in ("completed", "failures", "observed_hits", "hit_rounds")):
                    raise ValueError(f"이전 기준 적중 회차 재현 오류 {c} {a}")
        comparisons = {a: paired_metrics(rows, suffixes, hit_rounds, c, ref, a)
                       for ref, candidates in GROUPS.items() for a in candidates}
        counts[str(c)] = {"arms": arms, "vs_reference": comparisons}
    return {"attempted_rounds": len(ROUNDS), "groups": GROUPS, "counts": counts}
