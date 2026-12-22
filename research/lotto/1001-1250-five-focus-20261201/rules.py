"""Prior-only top-15 rules. Input rows contain six 1-based main balls, then the bonus.

All outputs are 0-based ball IDs. Break final ties by ascending ball ID.
"""

from itertools import combinations


BALLS = range(45)
FOCUS_SIZE = 15


def frequencies(draws):
    counts = [0] * 45
    for draw in draws:
        for b in draw:
            counts[b] += 1
    return counts


def consensus(draws):
    """Minimize worst rank in last 16 and preceding 156, then minimize rank sum.

    Competition rank is one plus the number of balls with a strictly larger count.
    """
    def ranks(window):
        counts = frequencies(window)
        return [1 + sum(other > count for other in counts) for count in counts]

    recent = ranks(draws[-16:])
    earlier = ranks(draws[-172:-16])
    return sorted(BALLS, key=lambda b: (max(recent[b], earlier[b]), recent[b] + earlier[b], b))[:FOCUS_SIZE]


def gap(draws):
    """Rank by consecutive missed prior draws. A never-seen ball missed all recorded draws."""
    missed = [len(draws)] * 45
    for distance, draw in enumerate(reversed(draws)):
        for b in draw:
            if missed[b] == len(draws):
                missed[b] = distance
    return sorted(BALLS, key=lambda b: (-missed[b], b))[:FOCUS_SIZE]


def successor(draws):
    """Rank by following-draw rate after similar draws minus rate in all following draws.

    A pair (D, next D) is eligible only if both are historical. 'Similar' means
    at least two main balls shared with the most recent prior draw. With M matched
    pairs out of P eligible pairs the rank numerator is P*matchedHits - M*allHits.
    """
    last = set(draws[-1])
    pairs = len(draws) - 1
    all_hits = frequencies(draws[1:])
    matched_hits = [0] * 45
    matched = 0
    for past, following in zip(draws, draws[1:]):
        if len(last.intersection(past)) >= 2:
            matched += 1
            for b in following:
                matched_hits[b] += 1
    excess = [pairs * matched_hits[b] - matched * all_hits[b] for b in BALLS]
    return sorted(BALLS, key=lambda b: (-excess[b], b))[:FOCUS_SIZE]


def pair(draws):
    """Seed by marginal count, then add the ball with greatest summed pair residual.

    For N draws the expected pair count benchmark is (75/88)*countA*countB/N.
    The factor is (5/44)/(6/45), the uniform no-replacement pair correction.
    Keep the signed, unrounded residual scaled by 88*N, including negative values.
    """
    counts = frequencies(draws)
    paired = [[0] * 45 for _ in BALLS]
    for draw in draws:
        for a, b in combinations(draw, 2):
            paired[a][b] += 1
            paired[b][a] += 1
    available = set(BALLS)
    chosen = [min(BALLS, key=lambda b: (-counts[b], b))]
    available.remove(chosen[0])
    scores = [0] * 45
    while len(chosen) < FOCUS_SIZE:
        a = chosen[-1]
        for b in available:
            scores[b] += 88 * len(draws) * paired[a][b] - 75 * counts[a] * counts[b]
        best = min(available, key=lambda b: (-scores[b], b))
        chosen.append(best)
        available.remove(best)
    return chosen


def joint(draws):
    """Greedily maximize sum of C(draw overlap,3), then try one exact 4+ swap.

    For each added ball, compare increments in summed C(k,3), then C(k,2),
    then k. A swap must strictly increase the number of historical draws with
    at least four focused balls. Equal best gains use ascending (old,new) IDs.
    """
    containing = [[] for _ in BALLS]
    draw_masks = [0] * 45
    for i, draw in enumerate(draws):
        for b in draw:
            containing[b].append(i)
            draw_masks[b] |= 1 << i
    overlap = [0] * len(draws)
    available = set(BALLS)
    chosen = []
    while len(chosen) < FOCUS_SIZE:
        def increments(b):
            ks = [overlap[i] for i in containing[b]]
            return sum(k * (k - 1) // 2 for k in ks), sum(ks), len(ks), -b
        best = max(available, key=increments)
        chosen.append(best)
        available.remove(best)
        for i in containing[best]:
            overlap[i] += 1
    three = sum(1 << i for i, k in enumerate(overlap) if k == 3)
    four = sum(1 << i for i, k in enumerate(overlap) if k == 4)
    best_gain, best_swap = 0, None
    for old in sorted(chosen):
        for new in sorted(available):
            gain = (three & draw_masks[new] & ~draw_masks[old]).bit_count()
            loss = (four & draw_masks[old] & ~draw_masks[new]).bit_count()
            if gain - loss > best_gain:
                best_gain, best_swap = gain - loss, (old, new)
    if best_swap is not None:
        old, new = best_swap
        chosen[chosen.index(old)] = new
    return chosen


def groups(prior):
    if len(prior) < 172:
        raise ValueError("Need at least 172 prior draws for the two disjoint consensus windows")
    draws = [tuple(n - 1 for n in row[:6]) for row in prior]
    window = draws[-156:]
    return {
        "consensus": consensus(draws), "gap": gap(draws), "successor": successor(draws),
        "pair": pair(window), "joint": joint(window),
    }
