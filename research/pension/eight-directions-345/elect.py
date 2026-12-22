"""Freeze all decisions using the first 156 draws only."""
from collections import defaultdict
from pathlib import Path
import gzip
import hashlib
import heapq
import json
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "unified-500-345"
PLAN = json.loads((HERE / "plan.json").read_text())
NAMES = PLAN["families"]
LAYOUTS = PLAN["layout"]
WINDOWS = [12,16,20,24,28,32,39,45,52,60,72,90]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(key):
    family = key // 1000000
    layout = key // 100000 % 10
    variant = key % 100000 - 1
    assert family in range(1,9) and layout in range(3) and variant in range(36864)
    return dict(id=key, family=family, layout=layout, name=NAMES[family-1], policy=LAYOUTS[layout],
                window=WINDOWS[variant % 12], mode=variant // 12 % 8, trust=20+10*(variant // 96 % 8),
                option=variant // 768 % 8, shape=variant // 6144 % 6)


def rank(line, batch):
    fields = line.split()
    key = int(fields[0])
    a, b, c = [list(map(int, fields[j:j+6])) for j in (1,7,13)]
    for row in (a,b,c):
        assert row[0]+row[1] == row[3]+row[4] and row[2]<=row[1] and 0<=row[4]<=batch
        assert row[5] == [batch, batch//2, 0][key//100000%10]
    totals = [sum(col) for col in zip(a,b,c)]
    score = totals[4] + min(b[4]-a[4], c[4]-b[4])
    return key, (score,totals[1],totals[3],totals[0]+totals[1],-key)


def screen():
    tried, unique, seconds = (HERE / "design.txt").read_text().split()
    counts = defaultdict(int)
    leaders = defaultdict(list)
    with gzip.open(HERE / "design.log.gz", "rt") as f:
        for line in f:
            key, ranking = rank(line, 80)
            group = key // 100000
            counts[group] += 1
            if len(leaders[group]) < 6:
                heapq.heappush(leaders[group], (ranking,key))
            else:
                heapq.heappushpop(leaders[group], (ranking,key))
    assert sum(counts.values()) == int(unique) and len(leaders) == 24 and int(tried) % 24 == 0
    ids = [key for group in sorted(leaders) for _,key in sorted(leaders[group],reverse=True)]
    assert len(set(ids)) == 144
    with (HERE / "screened.txt").open("x") as f:
        f.writelines(f"{key}\n" for key in ids)
    with (HERE / "screen.json").open("x") as f:
        json.dump(dict(tried=int(tried), unique=int(unique), counts=counts, seconds=float(seconds),
                       hash=digest(HERE/"design.log.gz")),f,indent=2)
    print("prescreen", len(ids), "shortlisted across", len(leaders), "groups")


def lock():
    eligible = defaultdict(list)
    with (HERE / "selection.txt").open() as source:
        for line in source:
            key, ranking = rank(line,1280)
            eligible[key//100000].append((ranking,key))
    assert len(eligible) == 24 and all(len(group) == 6 for group in eligible.values())
    finalists = [decode(max(eligible[group])[1]) for group in sorted(eligible)]
    reference = json.loads((OLD/"reference.json").read_text())
    prior = json.loads((OLD/"locked.json").read_text())
    assert PLAN["historySha256"] == digest(OLD/"history.txt") == reference["history"]
    for name in ["PensionPool.java","Compare.java"]:
        assert digest(OLD/name) == prior["hashes"][name]
    for file, expected in reference["hashes"].items():
        if file.endswith(".kt"):
            assert digest(HERE.parents[2] / file) == expected
    with (HERE/"finalists.txt").open("x") as out:
        out.writelines(f"{item['id']}\n" for item in finalists)
    evidence = ["plan.json","Directions.java","Campaign.java","Confirm.java","elect.py","screened.txt",
                "screen.json","selection.txt","finalists.txt","../unified-500-345/PensionPool.java",
                "../unified-500-345/Compare.java","../unified-500-345/history.txt","../unified-500-345/reference.json"]
    with (HERE/"locked.json").open("x") as out:
        json.dump(dict(finalists=finalists, hashes={n:digest(HERE/n) for n in evidence}),
                  out,ensure_ascii=False,indent=2)
    print("locked ids", [item["id"] for item in finalists])


if __name__ == "__main__":
    {"screen":screen, "lock":lock}[sys.argv[1]]()
