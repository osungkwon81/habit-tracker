"""Grade the five archived raw-pool cases, including the original bonus number."""

import json
import runpy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
trial = runpy.run_path(str(ROOT / "replay.py"))
engine, old = trial["engine"], trial["old"]


def upper_prizes(pool, order, slots):
    main = sum(1 << slot for slot in slots[:6])
    bonus_bit = 1 << slots[6]
    tickets = []

    def record(rank, mask):
        if mask in pool:
            tickets.append({"grade": rank, "numbers": sorted(order[i] + 1 for i in range(45) if mask & (1 << i))})

    record(1, main)
    for dropped in slots[:6]:
        five = main ^ (1 << dropped)
        for i in range(45):
            bit = 1 << i
            if main & bit == 0:
                record(2 if bit == bonus_bit else 3, five | bit)
    return tickets


def main(archive):
    summary = json.loads((archive / "summary.json").read_bytes())
    plan = json.loads((archive / "plan.json").read_bytes())
    sha = trial["sha"]
    assert summary["status"] == "complete" and sha(archive / "rounds.jsonl") == summary["roundsSha256"]
    assert sha(ROOT / "replay.py") == plan["sourceSha256"] and sha(engine["SOURCE"]) == plan["inputSha256"]
    assert all(sha(ROOT.parent / name) == expected for name, expected in plan["runtimeSourceHashes"].items())
    draws = engine["load_draws"]()
    records = [json.loads(line) for line in (archive / "rounds.jsonl").read_bytes().splitlines()]
    assert [r["draw"] for r in records] == list(range(trial["FIRST"], trial["LAST"] + 1))
    cases = trial["CASES"]
    totals = {c: [0] * 6 for c in cases}
    by_round = []
    for ref in records:
        draw = ref["draw"]
        assert ref["historyThrough"] == draw - 1 and ref["poolSeed"] == 0x145B2 + draw * 1_000_003
        focus = [n - 1 for n in ref["top15"]]
        assert len(set(focus)) == 15
        order = trial["prior"]["trend"]["label_order"](focus)
        actual = draws[draw - 1]
        slots = old["permuted_positions"](order, [n - 1 for n in actual])
        row = {"draw": draw, "winningMain": actual[:6], "bonus": actual[6], "cases": {}}
        for case in cases:
            pool, _ = engine["make_pool"]([float(case)] * 15 + [1.] * 30, ref["poolSeed"])
            grades = engine["grade"](pool, [pos + 1 for pos in slots])
            tickets = upper_prizes(pool, order, slots)
            assert len(pool) == sum(grades) == 12000 and grades[5] == ref["exactFifth"][case]
            assert grades[1:4] == [sum(t["grade"] == k for t in tickets) for k in (1, 2, 3)]
            totals[case] = [a + b for a, b in zip(totals[case], grades)]
            row["cases"][case] = {"counts": grades, "topThreeTickets": tickets}
        by_round.append(row)
        if len(by_round) % 50 == 0:
            print(f"{len(by_round)}/{len(records)}", flush=True)
    results = {}
    for case, counts in totals.items():
        best = next(i for i in range(1, 6) if counts[i])
        results[case] = {"bestGrade": best, "counts": counts, "bestDraws": [
            row["draw"] for row in by_round if row["cases"][case]["counts"][best]]}
    trial["save"](archive / "prizes.json", {
        "status": "complete", "rounds": len(records), "poolSize": 12000, "cases": results,
        "countIndex": "0=no prize, 1..5=exact prize grade", "referenceRoundsSha256": summary["roundsSha256"],
        "scriptSha256": sha(Path(__file__)), "byRound": by_round,
    })
    print(json.dumps(results), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
