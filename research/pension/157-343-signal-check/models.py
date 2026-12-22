"""Forecast ordinary three-digit suffixes from strictly earlier draws, oldest first."""
from itertools import product
from math import fsum, isclose, isfinite


NAMES = ("position", "recent", "adjacent", "shape", "step")
DIGITS = range(10)
SUFFIXES = tuple(product(DIGITS, repeat=3))
SHAPE_SIZES = {"AAA": 10, "AAB": 90, "ABA": 90, "ABB": 90, "ABC": 720}


def shape_of(h, t, u):
    if h == t:
        return "AAA" if t == u else "AAB"
    if h == u:
        return "ABA"
    return "ABB" if t == u else "ABC"


def smooth_rows(rows):
    normalized = []
    for counts in rows:
        total = fsum(counts) + 100
        normalized.append([(count + 10) / total for count in counts])
    return normalized


def forecasts(history: list[str]) -> dict[str, list[float]]:
    if not history or any(len(n) != 6 or not n.isascii() or not n.isdigit() for n in history):
        raise ValueError("시간순으로 정렬한 과거 6자리 당첨번호가 필요합니다.")
    position = [[0] * 10 for _ in range(3)]
    recent = [[0.0] * 10 for _ in range(3)]
    tens_given_hundreds = [[0] * 10 for _ in DIGITS]
    units_given_tens = [[0] * 10 for _ in DIGITS]
    shape_counts = dict.fromkeys(SHAPE_SIZES, 0)
    steps = [[0] * 10 for _ in range(3)]
    previous = None
    for i, number in enumerate(history):
        digits = tuple(map(int, number[-3:]))
        age = len(history) - 1 - i
        weight = 2 ** (-age / 26)
        for j, d in enumerate(digits):
            position[j][d] += 1
            recent[j][d] += weight
            if previous is not None:
                steps[j][(d - previous[j]) % 10] += 1
        h, t, u = digits
        tens_given_hundreds[h][t] += 1
        units_given_tens[t][u] += 1
        shape_counts[shape_of(h, t, u)] += 1
        previous = digits

    position = smooth_rows(position)
    recent = smooth_rows(recent)
    ht = smooth_rows(tens_given_hundreds)
    tu = smooth_rows(units_given_tens)
    steps = smooth_rows(steps)
    shape_probability_per_suffix = {
        key: (shape_counts[key] + 100 * size / 1000) / (len(history) + 100) / size
        for key, size in SHAPE_SIZES.items()
    }
    last_h, last_t, last_u = previous
    distributions = {name: [] for name in NAMES}
    for h, t, u in SUFFIXES:
        distributions["position"].append(position[0][h] * position[1][t] * position[2][u])
        distributions["recent"].append(recent[0][h] * recent[1][t] * recent[2][u])
        distributions["adjacent"].append(0.1 * ht[h][t] * tu[t][u])
        distributions["shape"].append(shape_probability_per_suffix[shape_of(h, t, u)])
        distributions["step"].append(
            steps[0][(h - last_h) % 10] * steps[1][(t - last_t) % 10] * steps[2][(u - last_u) % 10]
        )
    for name, probabilities in distributions.items():
        if not all(isfinite(p) and p > 0 for p in probabilities) or not isclose(fsum(probabilities), 1, rel_tol=0, abs_tol=1e-12):
            raise ArithmeticError(f"{name} 끝 세 자리 확률 분포 오류")
    return distributions
