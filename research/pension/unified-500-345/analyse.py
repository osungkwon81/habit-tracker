"""Summarise all paired methods. Resample draws as clusters, never individual seed repeats."""
from collections import defaultdict
import json
import random

from rank_cases import HERE, sha, GOALS

KEYS = ("seventh sixth first multi any pairs n failed "
        "raw7 raw6 raw1 rawCoverage rawExactBatches "
        "short7 short6 short1 shortCoverage shortExactBatches fifth seventhBatches sixthBatches").split()


def totals(rows):
    total = {name:sum(col) for name, col in zip(KEYS, zip(*rows), strict=True)}
    assert total["any"] + total["multi"] == total["seventh"] + total["sixth"]
    assert total["seventh"] + total["sixth"] >= total["first"]
    assert total["sixthBatches"] == total["sixth"] and total["multi"] <= total["pairs"]
    return total


def read_panel(name, count, ids, history):
    out = defaultdict(dict)
    for line in (HERE / f"{name}.txt").read_text().splitlines():
        code, draw, *row = map(int, line.split())
        assert code in ids and 157 <= draw <= 345 and row[6] == count and len(row) == len(KEYS)
        assert draw not in out[code]
        out[code][draw] = row
    assert set(out) == set(ids) and all(len(d) == 189 for d in out.values())
    events = defaultdict(list)
    for line in (HERE / f"{name}-first.txt").read_text().splitlines():
        key, draw, seed, side, raw, ranked, issued = line.split()
        r = int(draw)
        g, n = history[r]
        events[int(key)].append(dict(draw=r, group=g, number=n, offset=int(seed), pool=side, raw=int(raw),
                                     shortlist=int(ranked), issued=int(issued)))
    result = {}
    for key, draws in out.items():
        panel = totals(draws.values())
        assert len(events[key]) == panel["first"]
        result[key] = dict(all=panel, last=totals([draws[345]]), firstEvents=events[key],
                           segments=[totals([draws[r] for r in range(start, start + 63)]) for start in (157, 220, 283)])
    return result, out


def intervals(rows, comparisons):
    # Circular blocks of 13 consecutive draws keep nearby rounds together.
    # Each replicate is exactly 189 draw clusters, with the same indices across methods.
    rng = random.Random(2026121604)
    n = 189
    repetitions = 30000
    samples = [tuple(rng.randrange(n) for _ in range(15)) for _ in range(repetitions)]
    result = {}
    for key, control in comparisons:
        pair = {}
        for index in (0, 1, 3, 4):
            differences = []
            for draw in range(157, 346):
                current = rows[key][draw]
                other = rows[control][draw]
                assert current[6] == other[6]
                differences.append((current[index] - other[index]) * 1000 / current[6])
            observed = sum(differences) / n
            circular = differences * 2
            full = [sum(circular[i:i+13]) for i in range(n)]
            partial = [sum(circular[i:i+7]) for i in range(n)]
            estimates = sorted((sum(full[j] for j in sample[:14]) + partial[sample[14]]) / n for sample in samples)
            def interval(tests):
                tail = int(repetitions * 0.025 / tests)
                return [round(estimates[tail], 5), round(estimates[-tail-1], 5)]
            pair[KEYS[index]] = dict(difference=round(observed, 5), ci95=interval(1),
                        family95=interval(4 * len(comparisons)), higherRounds=sum(d > 0 for d in differences),
                        lowerRounds=sum(d < 0 for d in differences))
        result[f"{key}/{control}"] = pair
    return result


def main():
    lock = json.loads((HERE / "locked.json").read_text())
    assert all(sha(path) == expected for path, expected in lock["hashes"].items())
    discovery = json.loads((HERE / "screen.json").read_text())
    assert sha("search.log.gz") == discovery["searchHash"]
    ids = [item["id"] for item in lock["methods"]]
    history = {}
    for line in (HERE / "history.txt").read_text().splitlines()[1:]:
        r, g, n = line.split()
        history[int(r)] = (int(g), n)
    seeds, elapsed = (HERE / "duration.txt").read_text().split()
    panels = {}
    files = ["locked.json", "duration.txt", "analyse.py"]
    for name, count in [("original",3), ("prior-six",6), ("fresh",int(seeds))]:
        panels[name], rows = read_panel(name, count, ids, history)
        files.extend([f"{name}.txt", f"{name}-first.txt"])
    reference = json.loads((HERE / "reference.json").read_text())
    for index, name in enumerate(("original", "prior-six")):
        scores = reference["panels"][index]["scores"]
        assert all(panels[name][-1]["all"][key] == value for key, value in scores.items())
    eligible = [key for key in ids if panels["fresh"][key]["all"]["failed"] == 0]
    comparisons = [(key, base) for base in (-1, -4) for key in eligible
                   if key != base and (base == -1 or key != -1)]
    results = dict(seeds=int(seeds), seconds=float(elapsed), tried=discovery["tried"], unique=discovery["totals"]["unique"],
                   methods=lock["methods"], goals=lock["goals"], panels=panels,
                   differences=intervals(rows, comparisons),
                   uncertainty="1,000묶음당 차이. 같은 회차의 시드를 묶어서 13회 연속 순환 블록을 3만 번 재추출. "
                   "family95는 최종 비교 쌍 × 4개 지표를 본페로니 보정. 기존 회차에서 탐색한 효과는 제거할 수 없다.",
                   hashes={name:sha(name) for name in files})
    with (HERE / "results.json").open("x") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("fresh offsets", seeds, "seconds", elapsed, "goals", lock["goals"])
    for name, method in panels.items():
        print(name)
        for code, data in method.items():
            row = data["all"]
            print(code, "counts", *(row[k] for k in KEYS[:8]), "per 1k",
                  *(round(1000 * row[k] / row["n"], 3) for k in KEYS[:6]),
                  "345", *(data["last"][k] for k in KEYS[:5]))
    for goal in GOALS:
        key = lock["goals"][goal]
        print(goal, results["differences"].get(f"{key}/-1"))


if __name__ == "__main__":
    main()
