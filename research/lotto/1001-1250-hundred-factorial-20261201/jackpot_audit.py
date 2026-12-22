"""Independent final-ticket scoring and exact-first-prize exposure of frozen historical selections."""
import math


def audit(rows, sources, methods, winning_by_draw):
    total = math.comb(45, 6)
    draws = [row["draw"] for row in rows]
    if draws != list(range(1001, 1251)) or len(sources) != 10 or len(methods) != 10:
        raise ValueError("expected 250 chronological draws and a 10 by 10 matrix")
    controls = ("tournament", "random")
    grade_counts = [0] * 5
    control_counts = [0] * 5
    all_sizes, opportunities = [], []
    conditional_sum = 0.
    first_dates, control_first_dates, raw_dates = [], set(), set()
    within_sum = {s: [0, 0, 0] for s in sources}
    source_eligible = {s: [0, 0, 0] for s in sources}
    cell_first = {s: {m: [0, 0, 0] for m in methods} for s in sources}
    for row in rows:
        d = row["draw"]
        official = winning_by_draw[d]
        if len(official) != 7 or len(set(official)) != 7 or any(n < 1 or n > 45 for n in official):
            raise ValueError(f"invalid main and bonus numbers on draw {d}")
        if len(row["replicas"]) != 3:
            raise ValueError(f"incomplete replicas on draw {d}")
        main = sum(1 << (n-1) for n in official[:6])
        bonus = 1 << (official[6]-1)
        union = set()
        for seed, replica in enumerate(row["replicas"]):
            for s in sources:
                data = replica[s]
                raw = data["raw"]
                if len(raw) != 6 or sum(raw) != 12000 or raw[1] not in (0, 1):
                    raise ValueError(f"invalid raw grade totals on draw {d}, {s}, seed {seed}")
                within = set()
                new_hit, control_hit = [], []
                for m in (*methods, *controls):
                    choices = data["choices"][m]
                    games, grades = choices["games"], choices["grades"]
                    if len(games) != 10 or len(set(games)) != 10 or len(grades) != 10:
                        raise ValueError(f"incomplete ten-ticket selection on draw {d}, {s}/{m}, seed {seed}")
                    is_new = m in methods
                    tally = grade_counts if is_new else control_counts
                    for game, stored in zip(games, grades, strict=True):
                        if game <= 0 or game.bit_length() > 45 or game.bit_count() != 6:
                            raise ValueError(f"invalid ticket on draw {d}, {s}/{m}, seed {seed}")
                        # Two 6-number sets differ in 2 bits per replacement.
                        substitutions = (game ^ main).bit_count() // 2
                        if substitutions == 0:
                            actual = 1
                        elif substitutions == 1:
                            actual = 2 if game & bonus else 3
                        elif substitutions in (2, 3):
                            actual = substitutions + 2
                        else:
                            actual = 0
                        if actual != stored or raw[actual] < 1:
                            raise ValueError(f"grade mismatch on draw {d}, {s}/{m}, seed {seed}")
                        if actual:
                            tally[actual-1] += 1
                    if is_new:
                        within.update(games)
                    if main in games:
                        if is_new:
                            new_hit.append(m)
                            cell_first[s][m][seed] += 1
                        else:
                            control_hit.append(m)
                            control_first_dates.add(d)
                union.update(within)
                within_sum[s][seed] += len(within)
                if raw[1]:
                    raw_dates.add(d)
                    source_eligible[s][seed] += 1
                    uniform_mass = len(within) / 12000
                    conditional_sum += uniform_mass
                    opportunities.append({
                        "draw": d, "seed": seed, "source": s, "rawFirstCount": raw[1],
                        "distinctSelectedFromPool": len(within), "newMethodsRetaining": new_hit,
                        "controlMethodsRetaining": control_hit,
                        "uniformWinningSlotConditionalFraction": uniform_mass,
                    })
        if main in union:
            first_dates.append(d)
        all_sizes.append(len(union))
    return {
        "totalGrades": grade_counts, "controlTotalGrades": control_counts,
        "exactJackpotDraws": first_dates, "controlJackpotDraws": sorted(control_first_dates),
        "distinctTicketDrawPairs": sum(all_sizes), "meanUnionPerDraw": sum(all_sizes)/len(all_sizes),
        "minUnion": min(all_sizes), "maxUnion": max(all_sizes),
        "frozenFairChanceAnyJackpot": -math.expm1(sum(math.log1p(-u/total) for u in all_sizes)),
        "expectedWinningDraws": sum(all_sizes)/total,
        "oneBatch250DrawChance": -math.expm1(len(all_sizes)*math.log1p(-10/total)),
        "meanWithinSourceSeedUnion": {s: [u/len(rows) for u in subtotal] for s,subtotal in within_sum.items()},
        "rawJackpotOpportunityCount": len(opportunities),
        "rawJackpotDistinctDraws": sorted(raw_dates), "rawOpportunities": opportunities,
        "rawJackpotEligibleBySourceSeed": source_eligible, "selectedJackpotByCellSeed": cell_first,
        "withinRawExpectedUniformOpportunityRetentions": conditional_sum,
        "assumptions": "Union metrics exclude controls. Freeze the historical portfolios and generate an independent uniform main combination at each date; this is a design diagnostic. Raw opportunities are source/seed/date records; their conditional fractions assume the winning slot is uniform among that pool's 12000 unique tickets. The sum is an expected number of retained opportunity records, not an at-least-one probability or independent draw count.",
    }
