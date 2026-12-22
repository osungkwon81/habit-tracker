"""Paired draw-level summaries for the frozen eight-family comparison."""
from collections import defaultdict
import json
from statistics import mean
from pathlib import Path
from elect import HERE, OLD, digest, NAMES, LAYOUTS, decode

FIELDS = ["seventh","sixth","first","multi","any","pairs","total"]
PERIODS = [(157,219),(220,282),(283,345)]


def read(name):
    return json.loads((HERE / name).read_text())


def collect(name, keys, seeds):
    raw = {key:[{},{}] for key in keys}
    for line in (HERE/f"{name}.txt").read_text().splitlines():
        key,half,r,n,*row = map(int,line.split())
        assert len(row) == 6 and key in keys and 157 <= r <= 345 and r not in raw[key][half]
        assert row[0]+row[1] == row[3]+row[4] and 0 <= row[2] <= row[1] <= row[4] <= n
        assert row[3] <= row[5] <= n
        raw[key][half][r] = dict(zip(FIELDS, row+[row[0]+row[1]]), n=n)
    history = {}
    for line in (OLD/"history.txt").read_text().splitlines()[1:]:
        r,g,number = line.split()
        history[int(r)] = (int(g),number)
    first = defaultdict(list)
    for line in (HERE/f"{name}-first.txt").read_text().splitlines():
        key,r,offset,slot=map(int,line.split())
        group, number=history[r]
        assert 1 <= slot <= 4 and key in keys
        first[key].append(dict(round=r,group=group,number=number,slot=slot,offset=offset))
    combined = {}
    result = {}
    for key, halves in raw.items():
        assert all(len(h)==189 for h in halves)
        rows = {r:add([h[r] for h in halves]) for r in range(157,346)}
        combined[key] = rows
        assert all(row["n"] == seeds for row in rows.values())
        totals = add(rows.values())
        assert totals["first"] == len(first[key]) and totals["n"] == seeds * 189
        if key != 0 and name == "fresh":
            layout = -key - 1 if key < 0 else decode(key)["layout"]
            assert all(row["pairs"] == [seeds,seeds//2,0][layout] for row in rows.values())
        parts = by_period(rows)
        split = [by_period(h) for h in halves]
        trends = {}
        for field in ("any","total","seventh","sixth","multi"):
            trends[field] = dict(rising=rising(parts, field), both_halves=all(rising(h,field) for h in split))
        result[key] = dict(all=totals, periods=parts, halves=split, trend=trends,
                           last=rows[345], firstDraws=len({event["round"] for event in first[key]}),
                           firstEvents=first[key])
    return result,combined


def add(rows):
    rows = list(rows)
    return {field:sum(row[field] for row in rows) for field in FIELDS + ["n"]}


def by_period(rows):
    return [add([rows[r] for r in range(lo,hi+1)]) for lo,hi in PERIODS]


def rising(parts, field):
    a,b,c = [row[field]/row["n"] for row in parts]
    return a < b < c


def make_series(rows):
    # Work in counts per 1,000 batches for both prizes and hit batches.
    values = {}
    for k,table in rows.items():
        values[k] = {field:[1000 * row[field]/row["n"] for row in table.values()]
                     for field in ("any","total","seventh","sixth","multi")}
    comparisons = {}
    for key in rows:
        if key < 0:
            continue
        for metric in ("any","total"):
            x = values[key][metric]
            for earlier,later in ((0,1),(1,2),(0,2)):
                # Sample each 63-draw period separately. The primary end-to-start contrast
                # cannot include a draw from the middle period.
                a,b = earlier*63,later*63
                comparisons[f"{key}/{metric}/{earlier}-{later}"] = [x[a:a+63],x[b:b+63]]
        if key == 0:
            continue
        layout = decode(key)["layout"]
        for reference in (0,-1-layout):
            for metric in ("any","total","seventh","sixth","multi"):
                x = [a-b for a,b in zip(values[key][metric], values[reference][metric], strict=True)]
                comparisons[f"{key}/{metric}/vs{reference}"] = [x]
    return comparisons


def intervals(comparisons):
    import random
    from operator import itemgetter
    repeats = 100000
    rng = random.Random(34520261216)
    # Nine-draw circular blocks, seven per period. Reuse common block starts over comparisons.
    def samples(n):
        return [itemgetter(*(rng.randrange(n) for _ in range(n//9))) for j in range(repeats)]
    first, second, paired = samples(63), samples(63), samples(189)
    def sums(x):
        doubled = x+x
        return [sum(doubled[i:i+9]) for i in range(len(x))]
    def interval(values, tests):
        tail = int(repeats * 0.025 / tests)
        return [round(values[tail],4),round(values[-1-tail],4)]
    result = {}
    for label,series in comparisons.items():
        if len(series) == 2:
            a,b = map(sums,series)
            observed = mean(series[1]) - mean(series[0])
            values = sorted((sum(j(b))-sum(i(a)))/63 for i,j in zip(first,second))
        else:
            a = sums(series[0])
            observed = mean(series[0])
            values = sorted(sum(i(a))/189 for i in paired)
        result[label] = dict(delta=round(observed,4), ci95=interval(values,1),
                             adjusted=interval(values,len(comparisons)))
    return result


def show(report):
    fresh = report["fresh"]
    print("seeds",report["seeds"], "batches",fresh[0]["all"]["n"],"design",report["design"]["tried"],report["design"]["unique"])
    for layout in range(3):
        print("layout",layout)
        for key in [0,-1-layout]+[k for k in fresh if k > 0 and decode(k)["layout"] == layout]:
            row = fresh[key]
            def per(field, scale):
                return "/".join(f'{p[field]*scale/p["n"]:.2f}' for p in row["periods"])
            all_rows = row["all"]
            print(key, "any",per("any",100), "total",per("total",1000),
                  "7 6 1 multi any", *(all_rows[g] for g in FIELDS[:5]),
                  "rising",*(str(int(row["trend"][g]["rising"]))+str(int(row["trend"][g]["both_halves"])) for g in ("any","total")))


def main():
    design = read("screen.json")
    frozen = read("locked.json")
    assert all(digest(HERE/name) == expected for name,expected in frozen["hashes"].items())
    assert digest(HERE/"design.log.gz") == design["hash"]
    keys = [0,-1,-2,-3] + [item["id"] for item in frozen["finalists"]]
    seeds,elapsed = (HERE/"duration.txt").read_text().split()
    seeds = int(seeds)
    assert seeds % 16 == 0
    prior,_ = collect("original",keys,3)
    standard = read("../unified-500-345/reference.json")["panels"][0]["scores"]
    assert all(prior[0]["all"][k] == v for k,v in standard.items())
    assert prior[0]["firstEvents"] == [dict(round=309,group=4,number="867549",slot=4,offset=104729)]
    fresh,rows = collect("fresh",keys,seeds)
    report = dict(seeds=seeds, seconds=float(elapsed), design=design, methods=frozen["finalists"],
                  original=prior, fresh=fresh, periods=PERIODS)
    show(report)
    series = make_series(rows)
    report["intervals"] = intervals(series)
    report["intervalMethod"] = dict(unit="1,000묶음당 차이", family=len(series), block=9, resamples=100000,
        description="조건별 시드를 회차별 평균으로 묶어 9회 연속 순환 블록으로 추출. 구간 차이는 63회별 추출, 방식 차이는 189회 동일 추첨끼리 짝지은 차이. 95% 백분위 구간과 본페로니 보정 구간.")
    evidence = ["locked.json","duration.txt","fresh.txt","fresh-first.txt","fresh-hashes.txt",
                "original.txt","original-first.txt","original-hashes.txt","summarize.py"]
    report["hashes"] = {name:digest(HERE/name) for name in evidence}
    with (HERE/"results.json").open("x") as out:
        json.dump(report,out,ensure_ascii=False,indent=2)


if __name__ == "__main__":
    main()
