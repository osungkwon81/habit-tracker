"""Score frozen forecasts and issued selections using ordinary draw outcomes."""
import csv
import gzip
from math import exp, fsum, isclose, isfinite, log
from pathlib import Path
from random import Random
from struct import Struct

from models import NAMES


ARMS = ("baseline", "all_tens", "uniform", *NAMES)
COUNTS = (5, 10)
ROUND = Struct(">i")
PROBABILITIES = Struct(">1000d")


def read_selections(path):
    picks = {}
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["round", "count", "arm", "numbers", "failure"]:
            raise ValueError(f"번호 파일의 열 불일치 {path.name}")
        for row in reader:
            r, c, a = int(row["round"]), int(row["count"]), row["arm"]
            key = r, c, a
            if key in picks or None in row or None in row.values():
                raise ValueError(f"중복 행 또는 누락된 값 {key}")
            nums = tuple(row["numbers"].split(",")) if row["numbers"] else ()
            if (any(len(n) != 6 or not n.isascii() or not n.isdigit() for n in nums)
                    or len(set(nums)) != len(nums) or len(nums) > c
                    or bool(row["failure"]) != (len(nums) < c)):
                raise ValueError(f"발급 번호 형식 또는 완료 상태 오류 {key}")
            picks[key] = nums, row["failure"]
    return picks


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("회차별 확률 기록이 중간에 끊겼습니다.")
    return data


def score(probabilities: Path, selections: Path, draws: dict[int, str], last: int, prior_selections: Path):
    if last < 328:
        raise ValueError("157~328회 재생 자료가 필요합니다.")
    rounds = range(157, last + 1)
    picks = read_selections(selections)
    prior = read_selections(prior_selections)
    if set(picks) != {(r, c, a) for r in rounds for c in COUNTS for a in ARMS}:
        raise ValueError("회차·규모·방식이 계획과 다릅니다.")
    endings = {}
    for (r, c, a), (nums, failure) in picks.items():
        if c == 10 and picks[r, 5, a][0] != nums[:5]:
            raise ValueError(f"5번호가 10번호의 앞부분과 다릅니다 {r} {a}")
        if r <= 328 and a in ("baseline", "all_tens", "uniform") and prior[r, c, a] != (nums, failure):
            raise ValueError(f"기존 기준 번호·실패 상태 재현 오류 {r} {c} {a}")
        if a != "uniform":
            for i, n in enumerate(nums):
                if any(v[-2:] == n[-2:] for v in nums[max(0, i-3):i]):
                    raise ValueError(f"최근 3번호 끝 두 자리 중복 {r} {c} {a}")
        endings[r, c, a] = {int(n[-3:]) for n in nums}
    wins = {}
    for r in rounds:
        n = draws[r]
        if len(n) != 6 or not n.isascii() or not n.isdigit():
            raise ValueError(f"당첨번호 형식 오류 {r}")
        wins[r] = int(n[-3:])

    rows = []
    with gzip.open(probabilities, "rb") as stream:
        for r in rounds:
            if ROUND.unpack(read_exact(stream, ROUND.size))[0] != r:
                raise ValueError(f"확률 기록 회차 불일치 {r}")
            tie_order = list(range(1000))
            Random(0xE41 + r).shuffle(tie_order)
            for model in NAMES:
                p = PROBABILITIES.unpack(read_exact(stream, PROBABILITIES.size))
                if (not all(isfinite(v) and v > 0 for v in p)
                        or not isclose(fsum(p), 1.0, rel_tol=0, abs_tol=1e-12)):
                    raise ValueError(f"확률 분포 오류 {r} {model}")
                top5 = sorted(tie_order, key=p.__getitem__, reverse=True)[:5]
                suffix = wins[r]
                app5 = endings[r, 5, model]
                app10 = endings[r, 10, model]
                rows.append({
                    "round": r, "model": model, "actual_suffix": f"{suffix:03d}",
                    "actual_probability": p[suffix], "log_lr": log(1000 * p[suffix]),
                    "top5_suffixes": ",".join(f"{v:03d}" for v in top5),
                    "top5_hit": int(suffix in top5),
                    "app5_hit": None if picks[r, 5, model][1] else int(suffix in app5),
                    "app10_hit": None if picks[r, 10, model][1] else int(suffix in app10),
                    "app5_probability_mass": None if picks[r, 5, model][1] else fsum(p[v] for v in app5),
                })
        if stream.read(1):
            raise ValueError("마지막 회차 이후 확률 기록이 있습니다.")

    segments = {"replay": range(157, 329)}
    if last > 328:
        segments["extension"] = range(329, last + 1)
    summary = {"segments": {}}
    for name, interval in segments.items():
        arms = {}
        for a in ARMS:
            arms[a] = {}
            for c in COUNTS:
                valid = [r for r in interval if not picks[r, c, a][1]]
                hit_rounds = [r for r in valid if wins[r] in endings[r, c, a]]
                arms[a][str(c)] = {
                    "attempted": len(interval), "completed": len(valid), "failures": len(interval) - len(valid),
                    "hits": len(hit_rounds), "hit_rounds": hit_rounds,
                    "mean_fair_probability": fsum(len(endings[r, c, a]) / 1000 for r in valid) / len(valid) if valid else None,
                }
        forecasts = {}
        for model in NAMES:
            data = [row for row in rows if row["round"] in interval and row["model"] == model]
            total = fsum(row["log_lr"] for row in data)
            mean = total / len(data)
            top_hits = [row["round"] for row in data if row["top5_hit"]]
            mass = [row["app5_probability_mass"] for row in data if row["app5_probability_mass"] is not None]
            forecasts[model] = {
                "total_log_lr": total, "mean_log_lr": mean, "geo_probability_ratio": exp(mean),
                "e_value": exp(total), "e_at_least_100": total >= log(100),
                "unconstrained_top5_hits": len(top_hits), "unconstrained_top5_hit_rounds": top_hits,
                "mean_app5_probability_mass": fsum(mass) / len(mass) if mass else None,
            }
        summary["segments"][name] = {
            "first": interval.start, "last": interval.stop - 1, "draws": len(interval),
            "uniform_suffix_probability": 0.001, "forecasts": forecasts, "arms": arms,
        }
    return summary, rows
