"""Evaluate frozen five- and ten-number selections against ordinary draw suffixes."""

import csv
from math import comb, sqrt
from pathlib import Path


ROUNDS = range(157, 329)
COUNTS = (5, 10)
CANDIDATES = ("all_tens", "all_hundreds", "all_tens_hundreds", "recent_high", "recent_low")
MODELS = ("baseline", *CANDIDATES)
ARMS = (*MODELS, "uniform")


def indexed_rows(path, fields):
    with path.open(newline="", encoding="utf-8") as stream:
        result = {}
        for row in csv.DictReader(stream, delimiter="\t"):
            key = tuple(int(row[f]) if f in ("round", "count") else row[f] for f in fields)
            if key in result:
                raise ValueError(f"{path.name} 중복 행 {key}")
            result[key] = row
        return result


def digits(value, width):
    if len(value) != width or not value.isascii() or not value.isdecimal():
        raise ValueError(f"{width}자리 숫자 형식 오류 {value!r}")
    return value


def number_list(value, width):
    numbers = [digits(item, width) for item in value.split(",")] if value else []
    if len(numbers) != len(set(numbers)):
        raise ValueError(f"목록 내 중복 {value}")
    return numbers


def mean(values):
    return sum(values) / len(values) if values else None


def wilson_percent(hits, total):
    if not total:
        return None
    z = 1.959963984540054
    p = hits / total
    scale = 1 + z * z / total
    middle = (p + z * z / (2 * total)) / scale
    radius = z * sqrt(p * (1 - p) / total + z * z / (4 * total**2)) / scale
    return [100 * max(0, middle - radius), 100 * min(1, middle + radius)]


def analyze(selections: Path, stages: Path, draws: dict[int, str], prior_table: Path):
    rows = indexed_rows(selections, ("round", "count", "arm"))
    prior = indexed_rows(prior_table, ("round", "count", "arm"))
    stage_rows = indexed_rows(stages, ("round", "arm"))
    if set(rows) != {(r, c, a) for r in ROUNDS for c in COUNTS for a in ARMS}:
        raise ValueError("최종 번호 회차·규모·방식 누락 또는 초과")
    if set(stage_rows) != {(r, a) for r in ROUNDS for a in MODELS}:
        raise ValueError("출현형 후보 단계 회차·방식 누락 또는 초과")
    wins = {r: digits(draws[r], 6)[-3:] for r in ROUNDS}
    numbers, suffixes = {}, {}
    for key, row in rows.items():
        r, c, arm = key
        picks = number_list(row["numbers"], 6)
        if len(picks) > c or bool(row["failure"]) != (len(picks) < c):
            raise ValueError(f"완료 상태·번호 수 불일치 {key}")
        if arm in MODELS:
            for i, n in enumerate(picks):
                if any(n[-2:] == p[-2:] for p in picks[max(0, i - 3):i]):
                    raise ValueError(f"최근 3개와 끝 두 자리 중복 {key}")
        if arm in ("baseline", "uniform"):
            checked = prior[r, c, "recent3" if arm == "baseline" else "uniform"]
            if (row["numbers"], row["failure"], draws[r]) != (checked["numbers"], checked["failure"], checked["winning_number"]):
                raise ValueError(f"기존 재생 자료와 불일치 {key}")
        numbers[key] = picks
        suffixes[key] = {p[-3:] for p in picks}
    for r in ROUNDS:
        for a in ARMS:
            if numbers[r, 5, a] != numbers[r, 10, a][:5]:
                raise ValueError(f"5개·10개 접두 불일치 {r} {a}")

    stage_metrics = {}
    for a in MODELS:
        raw_sizes, short_sizes = [], []
        raw_hits, short_hits = [], []
        for r in ROUNDS:
            row = stage_rows[r, a]
            raw = set(number_list(row["raw_suffixes"], 3))
            short = set(number_list(row["short_suffixes"], 3))
            if len(raw) > 250 or len(short) > 50 or not short <= raw or bool(raw) != bool(short):
                raise ValueError(f"출현형 후보 단계 불일치 {r} {a}")
            # Alternation starts with APPEARED. Every odd slot uses its frozen shortlist.
            if any(n[-3:] not in short for n in numbers[r, 10, a][::2]):
                raise ValueError(f"출현형 최종 선택의 끝 세 자리 누락 {r} {a}")
            if raw:
                raw_sizes.append(len(raw))
                short_sizes.append(len(short))
                if wins[r] in raw:
                    raw_hits.append(r)
                if wins[r] in short:
                    short_hits.append(r)
        stage_metrics[a] = {"completed": len(raw_sizes), "failures": len(ROUNDS) - len(raw_sizes),
                            "mean_raw_unique_suffixes": mean(raw_sizes), "mean_short_unique_suffixes": mean(short_sizes),
                            "raw_hits": len(raw_hits), "short_hits": len(short_hits),
                            "raw_hit_rounds": raw_hits, "short_hit_rounds": short_hits}

    counts = {}
    for c in COUNTS:
        arms, paired_results = {}, {}
        for a in ARMS:
            valid = [r for r in ROUNDS if not rows[r, c, a]["failure"]]
            hits = [r for r in valid if wins[r] in suffixes[r, c, a]]
            arms[a] = {"completed": len(valid), "failures": len(ROUNDS) - len(valid),
                       "fair_mean_probability_percent": mean([len(suffixes[r, c, a]) / 10 for r in valid]),
                       "observed_hits": len(hits), "hit_rounds": hits,
                       "observed_rate_percent": 100 * len(hits) / len(valid) if valid else None,
                       "descriptive_wilson95_percent": wilson_percent(len(hits), len(valid))}
        for a in CANDIDATES:
            valid = [r for r in ROUNDS if not rows[r, c, a]["failure"] and not rows[r, c, "baseline"]["failure"]]
            changed_sets = changed_suffixes = neither = 0
            overlaps, both, baseline_only, candidate_only = [], [], [], []
            for r in valid:
                baseline, candidate = suffixes[r, c, "baseline"], suffixes[r, c, a]
                overlaps.append(len(baseline & candidate))
                changed_sets += set(numbers[r, c, "baseline"]) != set(numbers[r, c, a])
                changed_suffixes += baseline != candidate
                if wins[r] in baseline and wins[r] in candidate:
                    both.append(r)
                elif wins[r] in baseline:
                    baseline_only.append(r)
                elif wins[r] in candidate:
                    candidate_only.append(r)
                else:
                    neither += 1
            delta = len(candidate_only) - len(baseline_only)
            paired_results[a] = {"paired": len(valid), "changed_six_digit_sets": changed_sets,
                                 "changed_three_digit_suffix_sets": changed_suffixes, "mean_shared_suffixes": mean(overlaps),
                                 "both_hit_rounds": both, "baseline_only_hit_rounds": baseline_only,
                                 "candidate_only_hit_rounds": candidate_only, "neither_count": neither,
                                 "observed_delta_hits": delta,
                                 "observed_delta_percentage_points": 100 * delta / len(valid) if valid else None}
            if c == 5:
                discordant = len(candidate_only) + len(baseline_only)
                minority = min(len(candidate_only), len(baseline_only))
                lower_tail = sum(comb(discordant, k) for k in range(minority + 1)) / 2**discordant
                exact_p = min(1.0, 2 * lower_tail)
                paired_results[a]["exploratory_exact_mcnemar_two_sided_p"] = exact_p
                paired_results[a]["exploratory_bonferroni_five_p"] = min(1.0, len(CANDIDATES) * exact_p)
        counts[str(c)] = {"arms": arms, "vs_baseline": paired_results}
    return {"attempted_rounds": len(ROUNDS), "counts": counts, "appeared_stages": stage_metrics}
