"""Score the frozen 30-case experiment, keeping draw, seed and ticket budget distinct."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
import sys


_source = Path(__file__).resolve().parents[1] / "twenty-stage-methods" / "analyze.py"
_spec = spec_from_file_location("pension_twenty_stage_scoring", _source)
prior = module_from_spec(_spec)
sys.modules[_spec.name] = prior
_spec.loader.exec_module(prior)

NEW = tuple(range(1, 31))
ARMS = (0, -1, -12, -14, -17, *NEW)
SEEDS = {"sequence": "seq", "replicate": "rep", "third": "tri"}
BUDGETS = (5, 10)
TEST_COUNT = len(NEW) * len(BUDGETS)


def exact_comparison(pairs, winners):
    cells = Counter((bool(a.final & winners[a.round]), bool(b.final & winners[b.round]))
                    for a, b in pairs if a.complete and b.complete)
    gains, losses = cells[False, True], cells[True, False]
    n, discordant = sum(cells.values()), gains + losses
    tail = sum(comb(discordant, i) for i in range(min(gains, losses) + 1))
    p = min(1.0, 2 * tail / (2 ** discordant))
    return {
        "paired": n, "incomplete_pairs": len(pairs) - n, "gained": gains, "lost": losses,
        "both": cells[True, True], "neither": cells[False, False],
        "difference_pp": 100 * (gains - losses) / n if n else None,
        "p_exact": p if n else None, "p_bonferroni60": min(1.0, p * TEST_COUNT) if n else None,
        "ci95_pp": prior.paired_interval(gains, losses, n, .05) if n else None,
        "ci95_bonferroni60_pp": prior.paired_interval(gains, losses, n, .05 / TEST_COUNT) if n else None,
    }


def observations(rows):
    groups = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        arm, segment, r = row["arm"], row["segment"], row["round"]
        label = f"{segment}/{r}/{row['id']}/{arm}"
        prior.require(type(arm) is int and arm in ARMS and type(r) is int, label + ": 실험 ID 오류")
        if segment in SEEDS:
            prior.require(r in prior.ROUNDS and row["id"] == f"{SEEDS[segment]}-{r}", label + ": 순차 ID 오류")
            key = r
            entries = [(f"{segment}{n}", o) for n, o in prior.sequence(row, label).items()]
        else:
            t = row["type"]
            prior.require(segment in ("historical", "phone", "pending") and t in prior.TYPES,
                          label + ": 단독 생성 유형 오류")
            key = (r, t) if segment == "historical" else (r, row["id"], t)
            raw, short, final, attempts = prior.pool(row, label)
            entries = [(segment, prior.Observation(r, raw, short, final, bool(final), attempts))]
        for group, obs in entries:
            dest = groups[group][key]
            prior.require(arm not in dest, label + ": 중복 조건")
            dest[arm] = obs
    prior.require(set(groups["historical"]) == {(r, t) for r in prior.ROUNDS for t in prior.TYPES},
                  "157~341회 두 유형의 단독 재생이 누락됐습니다.")
    prior.require(Counter(k[0] for k in groups["phone"]) == {342: 5, 343: 23}, "기기 발급 28건 누락")
    prior.require(sorted((r, t) for r, _, t in groups["pending"]) == [(344, t) for t in prior.TYPES],
                  "344회 미추첨 두 유형 누락")
    for seed in SEEDS:
        for n in BUDGETS:
            prior.require(set(groups[f"{seed}{n}"]) == prior.ROUNDS, f"{seed}/{n}: 185회차 누락")
    expected = set(ARMS)
    for group, records in groups.items():
        for key, arms in records.items():
            prior.require(set(arms) == expected, f"{group}/{key}: 기준 또는 후보 방식 누락")
    return groups


def nominate(methods, n):
    rankings = []
    for arm in NEW:
        first, second = (methods[str(arm)][f"early_{s}{n}"] for s in ("sequence", "replicate"))
        # A partial batch is never credited as a success. The denominator is all 123 scheduled rounds.
        hits = (first["hits"]["final"], second["hits"]["final"])
        rankings.append((min(hits), sum(hits), -arm))
    return -max(rankings)[2]


def analyze(rows, history):
    groups = observations(rows)
    winners = {r: prior.BITS[n[-3:]] for r, (_, n) in history.items() if isinstance(n, str) and prior.SIX.fullmatch(n)}
    prior.require(prior.ROUNDS | {342, 343} <= set(winners), "채점할 일반 당첨번호 누락")
    methods = {}
    comparisons = {str(n): {} for n in BUDGETS}
    for arm in ARMS:
        result = {}
        for segment in ("historical", "phone", "pending"):
            pairs = [(record[0], record[arm]) for record in groups[segment].values()]
            result[segment] = prior.summary(pairs, None if segment == "pending" else winners)
            if segment == "phone":
                result["phone_by_round"] = {
                    str(r): prior.summary([(a, b) for a, b in pairs if b.round == r], winners) for r in (342, 343)
                }
        for seed in SEEDS:
            for n in BUDGETS:
                group = f"{seed}{n}"
                pairs = [(record[0], record[arm]) for record in groups[group].values()]
                result[group] = prior.summary(pairs, winners)
                result[f"early_{group}"] = prior.summary([(a, b) for a, b in pairs if b.round <= 279], winners)
                result[f"late_{group}"] = prior.summary([(a, b) for a, b in pairs if b.round >= 280], winners)
                if arm in NEW and seed == "sequence":
                    comparisons[str(n)][str(arm)] = exact_comparison(pairs, winners)
        methods[str(arm)] = result
    return {
        "methods": methods,
        "primary_paired": comparisons,
        "nominees": {str(n): nominate(methods, n) for n in BUDGETS},
    }
