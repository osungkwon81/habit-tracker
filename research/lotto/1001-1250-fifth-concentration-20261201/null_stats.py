"""Checks for exact fifth-prize counts and the rolling top-15 ranking signal."""

from math import comb


def ticket_planes(pool):
    """One bit per game, packed separately for each of the 45 ball numbers."""
    planes = [bytearray((len(pool) + 7) // 8) for _ in range(45)]
    for game_index, mask in enumerate(pool):
        if mask <= 0 or mask.bit_length() > 45 or mask.bit_count() != 6:
            raise ValueError("A game must contain six distinct balls in the range 1-45")
        byte_index, bit_index = divmod(game_index, 8)
        flag = 1 << bit_index
        while mask:
            lowest = mask & -mask
            planes[lowest.bit_length() - 1][byte_index] |= flag
            mask ^= lowest
    return tuple(int.from_bytes(plane, "little") for plane in planes)


def exact_fifth(planes, six_zero_based_indices):
    """Count games with exactly three of the six main balls, regardless of bonus."""
    units = twos = fours = 0
    for ball in six_zero_based_indices:
        present = planes[ball]
        carry = units & present
        fours ^= twos & carry
        twos ^= carry
        units ^= present
    return (units & twos & ~fours).bit_count()


def signal_test(total_high_hits, draws):
    """Exact one-sided fair-draw null for the total hits in adaptive pre-draw top-15s."""
    if draws <= 0 or not 0 <= total_high_hits <= 6 * draws:
        raise ValueError("Invalid number of draws or top-15 hits")
    counts = [comb(15, hits) * comb(30, 6 - hits) for hits in range(7)]
    outcomes = comb(45, 6)
    ways = [1]
    # Every set chosen using past draws has the same next-draw hit distribution.
    for _ in range(draws):
        expanded = [0] * (len(ways) + 6)
        for hits, multiplicity in enumerate(counts):
            for index, previous in enumerate(ways):
                expanded[index + hits] += previous * multiplicity
        ways = expanded
    denominator = outcomes ** draws
    assert sum(ways) == denominator

    def quantile(fortieths):
        cumulative = 0
        for value, count in enumerate(ways):
            cumulative += count
            if cumulative * 40 >= denominator * fortieths:
                return value
        raise ArithmeticError("Incomplete null distribution")

    return {
        "draws": draws,
        "observedTotalTop15": total_high_hits,
        "observedMeanPerDraw": total_high_hits / draws,
        "expectedTotal": 2 * draws,
        "expectedMeanPerDraw": 2,
        "upperTailP": sum(ways[total_high_hits:]) / denominator,
        "central95NullIntervalTotal": [quantile(1), quantile(39)],
        "singleDrawPmfZeroToSix": [count / outcomes for count in counts],
    }
