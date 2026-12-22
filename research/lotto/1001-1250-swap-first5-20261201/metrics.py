"""Observed grades and exact fair-draw coverage for a final five-game set."""

from collections import Counter
from itertools import combinations
from math import comb


BALL_BITS = tuple(1 << i for i in range(45))
ALL_DRAWS = comb(45, 6)


def _coverage(games, min_matches, max_pair_overlap):
    swaps = 6 - min_matches
    # Two tickets could both match k balls only if they share at least 2k-6.
    if max_pair_overlap < 2 * min_matches - 6:
        per_game = sum(comb(6, i) * comb(39, i) for i in range(swaps + 1))
        return len(games) * per_game
    covered = set(games)
    for game in games:
        inside = [bit for bit in BALL_BITS if bit & game]
        outside = [bit for bit in BALL_BITS if not bit & game]
        for count in range(1, swaps + 1):
            additions = [sum(bits) for bits in combinations(outside, count)]
            for removed in combinations(inside, count):
                fixed = game ^ sum(removed)
                covered.update(fixed | extra for extra in additions)
    return len(covered)


def assess(five_masks, balls):
    games = list(five_masks)
    if len(games) != 5 or len(set(games)) != 5 or any(
        g <= 0 or g.bit_length() > 45 or g.bit_count() != 6 for g in games
    ):
        raise ValueError("Expected five distinct six-number games.")
    if len(balls) != 7 or len(set(balls)) != 7 or not all(1 <= n <= 45 for n in balls):
        raise ValueError("Expected six winning balls followed by a distinct bonus ball.")
    winning = sum(1 << (n - 1) for n in balls[:6])
    bonus = 1 << (balls[6] - 1)
    grades = []
    for game in games:
        matches = (game & winning).bit_count()
        if matches == 5:
            grade = 2 if game & bonus else 3
        else:
            grade = {3: 5, 4: 4, 6: 1}.get(matches, 0)
        grades.append(grade)
    overlap = max((a & b).bit_count() for a, b in combinations(games, 2))
    return {
        "grades": grades, "maxPairOverlap": overlap,
        "coverage3Plus": _coverage(games, 5, overlap),
        "coverage4Plus": _coverage(games, 4, overlap),
    }


def _counts(sets, grade_limit):
    return [sum(0 < grade <= grade_limit for grade in item["grades"]) for item in sets]


def _arm_summary(sets):
    grades = Counter(grade for item in sets for grade in item["grades"])
    thresholds = {}
    for limit in (3, 4, 5):
        counts = _counts(sets, limit)
        thresholds[f"grade{limit}Plus"] = {"games": sum(counts), "hitDraws": sum(n > 0 for n in counts)}
    return {
        "grades": [grades[i] for i in range(6)],
        "maxPairOverlapDistribution": dict(sorted(Counter(item["maxPairOverlap"] for item in sets).items())),
        **thresholds,
    }


def _paired(arm_a, arm_b, limit):
    counts = list(zip(_counts(arm_a, limit), _counts(arm_b, limit)))
    return {
        "baselineOnly": sum(a > 0 and b == 0 for a, b in counts),
        "candidateOnly": sum(a == 0 and b > 0 for a, b in counts),
        "both": sum(a > 0 and b > 0 for a, b in counts),
        "neither": sum(a == b == 0 for a, b in counts),
        "candidateAheadByGameCount": sum(b > a for a, b in counts),
        "tiedByGameCount": sum(b == a for a, b in counts),
        "candidateBehindByGameCount": sum(b < a for a, b in counts),
    }


def _exact_summary(arm_a, arm_b, limit):
    key = f"coverage{limit}Plus"
    baseline = [x[key] for x in arm_a]
    candidate = [x[key] for x in arm_b]
    delta = [b - a for a, b in zip(baseline, candidate)]
    count = len(delta)
    return {
        "baselineMeanOutcomes": sum(baseline) / count,
        "candidateMeanOutcomes": sum(candidate) / count,
        "baselineMeanPct": 100 * sum(baseline) / (count * ALL_DRAWS),
        "candidateMeanPct": 100 * sum(candidate) / (count * ALL_DRAWS),
        "meanDeltaOutcomes": sum(delta) / count,
        "meanDeltaPercentagePoints": 100 * sum(delta) / (count * ALL_DRAWS),
        "candidateAhead": sum(d > 0 for d in delta), "tied": delta.count(0),
        "candidateBehind": sum(d < 0 for d in delta),
    }


def summarize(rows):
    if not rows or len({r["draw"] for r in rows}) != len(rows):
        raise ValueError("Expected a nonempty set of unique evaluation draws.")
    result = {"draws": len(rows), "gamesPerArm": len(rows) * 5}
    for strategy in ("diversified", "balanced"):
        arm_a = [row[strategy]["baseline"] for row in rows]
        arm_b = [row[strategy]["candidate"] for row in rows]
        common = [len(set(a["games"]) & set(b["games"])) for a, b in zip(arm_a, arm_b)]
        result[strategy] = {
            "baseline": _arm_summary(arm_a), "candidate": _arm_summary(arm_b),
            "paired": {f"grade{k}Plus": _paired(arm_a, arm_b, k) for k in (3, 4, 5)},
            "exactCoverage": {f"grade{k}Plus": _exact_summary(arm_a, arm_b, k) for k in (3, 4)},
            "sharedGames": {
                "total": sum(common), "meanPerDraw": sum(common) / len(common),
                "distribution": dict(sorted(Counter(common).items())), "identicalSetDraws": common.count(5),
            },
        }
    return result
