"""Only evaluate previously selected candidates on the unopened seed set."""
import json
from pathlib import Path

from review import HERE, SWAP, PAIR, Board, PREVIOUS, REF, digest, evaluate, qualifies, references, total


def select_fallback(baseline):
    targets=[p["scores"] for p in baseline]
    choices=[]
    with (HERE/"discovery.jsonl").open() as stream:
        next(stream)
        for line in stream:
            item=json.loads(line)
            rows=[row["scores"] for row in item["panels"]]
            if rows[0]["first"]<targets[0]["first"] or not all(
                p["sixth"]>=q["sixth"] for p,q in zip(rows,targets,strict=True)):
                continue
            choices.append(item)
    return {name:value for name,value in (
        ("동시 당첨 비교",max(choices,key=lambda row:(total(row,"multi"),total(row,"sixth"),total(row,"any")),default=None)),
        ("6등 이상 비교",max(choices,key=lambda row:(total(row,"sixth"),total(row,"multi"),total(row,"any")),default=None)),
    ) if value is not None}


def select_coverage(baseline):
    targets=[p["scores"]["any"] for p in baseline]
    with (HERE/"discovery.jsonl").open() as stream:
        next(stream)
        rows=(json.loads(line) for line in stream)
        eligible=(row for row in rows if qualifies(row,baseline) and all(
            p["scores"]["any"]>=t for p,t in zip(row["panels"],targets,strict=True)))
        return max(eligible,key=lambda row:(total(row,"multi"),total(row,"sixth"),total(row,"any")),default=None)


def check():
    plan=json.loads((HERE/"plan.json").read_bytes())
    discovered=json.loads((HERE/"summary.json").read_bytes())
    assert digest(HERE/"discovery.jsonl")==discovered["archive_sha256"]
    assert all(digest(HERE/name)==sha for name,sha in discovered["hashes"].items())
    offsets=plan["holdoutOffsets"]
    earlier=json.loads((PAIR/"additional-seeds.json").read_bytes())["offsets"]
    preceding=json.loads((SWAP/"plan.json").read_bytes())["new_offsets"]
    assert len(set(offsets))==6
    assert set(offsets).isdisjoint([*REF.OFFSET,*earlier,*preceding])
    candidates=discovered["chosen"].copy()
    fallback=not candidates
    if fallback:
        candidates=select_fallback(discovered["baseline"])
    else:
        balanced=select_coverage(discovered["baseline"])
        if balanced is not None and balanced["fingerprint"] not in {row["fingerprint"] for row in candidates.values()}:
            candidates["미당첨 유지 후보"]=balanced
    old=json.loads((PAIR/"search-results.json").read_bytes())
    old_swap=json.loads((SWAP/"summary.json").read_bytes())["best"]["top"]["config"]
    incumbent=PREVIOUS.search.Strategy(**old["selected"]["most_multiple"]["summary"]["rule"])
    _,_,draw,nums=PREVIOUS.core.load_inputs()
    fresh=HERE/"holdout-frozen.bin.gz"
    java_sha=PREVIOUS.extra.generate(fresh,offsets)
    boards=[Board(h,incumbent,tuple(old_swap),nums[:h.round-1],h.seed_index)
            for h in PREVIOUS.extra.read_extra(fresh,offsets,nums)]
    assert len(boards)==1134
    headline=references([boards])[0]
    original=references([boards],original=True)[0]
    results={}
    qualified=[]
    for label,case in candidates.items():
        row=evaluate(case["rule"],[boards],trace=True)
        item=row["panels"][0]
        value=item["scores"]
        reference=headline["scores"]
        if value["multi"]>reference["multi"] and value["sixth"]>=reference["sixth"] and not fallback:
            qualified.append(label)
        results[label]=dict(discovery=case["panels"],held=item,rule=case["rule"])
    latest=[b for b in boards if b.round==345]
    output=dict(offsets=offsets,baseline=headline,original=original,latest_baseline=references([latest])[0],
                exact_available=sum(any(b.winner in shortlist for shortlist in b.board.short) for b in boards),
                qualified=qualified,results=results,fallback=fallback,
                held_archive_sha256=digest(fresh),generated_java_sha256=java_sha,
                discovery_summary_sha256=digest(HERE/"summary.json"),source_sha256=digest(Path(__file__)))
    with (HERE/"holdout.json").open("x") as file:
        json.dump(output,file,ensure_ascii=False,indent=2)
        file.write("\n")
    print("기준",headline,"압축에 남은 1등",output["exact_available"],"조건 충족",qualified,flush=True)
    for label,item in results.items(): print(label,item["rule"],item["held"],flush=True)


if __name__=="__main__":
    check()
