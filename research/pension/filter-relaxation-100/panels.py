"""Compare two complete search panels on the same 185 historical draws."""
from hashlib import file_digest, sha256
from pathlib import Path
import gzip
import json
import sys

STAGES = ("raw", "short", "final")
SEEDS = ("sequence", "replicate", "third")
CASES = list(range(1, 101))


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def rounds(methods, cases, field, budget=10):
    return {stage: sorted({r for i in cases for seed in SEEDS
                           for r in methods[str(i)][seed+str(budget)][field][stage]}) for stage in STAGES}


def best(methods, cases):
    for digits, prize in ((6, 1), (5, 3), (4, 4), (3, 5)):
        if any(methods[str(i)][s+"10"]["tiers"][str(digits)]["final"] for i in cases for s in SEEDS):
            return prize
    return None


def winning_trace(folder):
    result = load(folder / "results.json")
    events = [e for e in result["events"] if e["arm"] in CASES and e["ordinary_suffix"] == 6]
    targets = {(e["id"], e["arm"]) for e in events}
    drawn = {r["round"]:r for r in load(folder.parent / "hundred-stage-methods/eligibility.json")["detail"]}
    hashes = set()
    stages = {}
    with gzip.open(folder/"frozen.jsonl.gz","rt") as f:
        for row in map(json.loads, f):
            key = row["id"], row["arm"]
            if key not in targets:
                continue
            for e in events:
                if (e["id"],e["arm"]) != key:
                    continue
                if e["segment"] in SEEDS:
                    typ = ("APPEARED","COLD_MIX")[(e["slot"]-1)%2]
                    stage = row["pools"][typ]
                    assert row["picks"][e["slot"]-1] == e["number"]
                else:
                    stage = row
                    assert row["selected"] == e["number"]
                assignment = (stage["raw_hash"],stage["short_hash"])
                hashes.update(assignment)
                stages[(*key,e["slot"])] = assignment
    lists = {}
    with gzip.open(folder/"pools-full.jsonl.gz","rt") as f:
        for row in map(json.loads,f):
            if row["hash"] in hashes:
                numbers = row["numbers"]
                assert sha256(",".join(numbers).encode("ascii")).hexdigest() == row["hash"]
                lists[row["hash"]] = numbers
            if len(lists) == len(hashes):
                break
    output = []
    for e in events:
        key = stages[e["id"],e["arm"],e["slot"]]
        raw, short = (lists[h] for h in key)
        item = dict(e, raw_position=raw.index(e["number"])+1, short_position=short.index(e["number"])+1,
                    raw_hash=key[0], short_hash=key[1], previous_filter_diagnostic=drawn.get(e["round"]))
        output.append(item)
    with (folder/"winning-trace.json").open("x") as f:
        json.dump(output,f,ensure_ascii=False,indent=2)
        f.write("\n")


def run(archive, folder):
    previous = folder.parent / "hundred-stage-methods"
    current = load(folder / "results.json")
    earlier = load(previous / "jackpot.json")
    baseline = load(previous / "eligibility.json")
    old_frozen = previous / "frozen.jsonl.gz"
    old_hash = digest(old_frozen)
    assert old_hash == earlier["frozen_sha256"] == current["verification"]["previous_frozen_sha256"]
    sys.path.insert(0, str(folder.parent / "phone-shortlist-study"))
    from load_archives import read_record
    ident, proof = next(iter(current["verification"]["bonus_input_proofs"].items()))
    body = read_record(archive / "user" / (ident + ".json.gz"))
    assert body["recordHash"] == proof["record"] and body["inputHash"] == proof["input"]
    official = {r["roundNo"]:r["bonusNumber"] for r in body["input"]["draws"]}
    old_bonus = set()
    with gzip.open(old_frozen,"rt") as f:
        for row in map(json.loads, f):
            if row["arm"] in CASES and row["segment"] in SEEDS and len(row["picks"]) == 10:
                if official[row["round"]] in row["picks"]:
                    old_bonus.add(row["round"])
    new, old = current["methods"], earlier["methods"]
    panels = {}
    for label, methods, bonus in (("previous",old, sorted(old_bonus)),
                                  ("current",new, rounds(new, CASES, "rounds_bonus")["final"])):
        panels[label] = {"normal":rounds(methods, CASES, "rounds6"),
                         "final_bonus_rounds":bonus, "final_ordinary_highest":best(methods, CASES)}
    eligible = set(baseline["common_eligible_rounds"])
    blocked = {stage: sorted(set(rs)-eligible) for stage,rs in panels["current"]["normal"].items()}
    per_gate = {}
    for g in range(5):
        subset = range(1+20*g,21+20*g)
        per_gate[g] = {kind:rounds(new, subset, field) for kind,field in (("normal","rounds6"), ("bonus","rounds_bonus"))}
    result = {"scope":"157~341회 순차 발급 최종 10개, 세 시드별 전체 신규 방식 참여, 서로 다른 회차 집합",
              "panels":panels,"recovered_previously_blocked":blocked,"per_gate":per_gate,
              "previous_eligibility_sha256":digest(previous/"eligibility.json"),"prior_frozen_sha256":old_hash,
              "current_frozen_sha256":current["frozen_sha256"]}
    with (folder/"panel.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__ == "__main__":
    if sys.argv[1] == "trace":
        winning_trace(Path(sys.argv[2]))
    else:
        run(*map(Path,sys.argv[1:]))
