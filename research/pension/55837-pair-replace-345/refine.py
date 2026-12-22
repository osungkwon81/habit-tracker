"""Hold the selected pair fixed while independently reviewing another ticket's suffix."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import sys
from time import monotonic

SPEC=importlib.util.spec_from_file_location("replacement345",Path(__file__).resolve().with_name("run.py"))
REPLACEMENT=importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name]=REPLACEMENT
SPEC.loader.exec_module(REPLACEMENT)

from replacement345 import (HERE, PRIOR, METRICS, WIDTHS, CHANCES, MASKS, PROFILES, Context, REF, core, digest, extra,
                 compatible, panel_baselines, validate, tally, search, target)

CUTS=(-16,-8,0,5,12,20)
PROFILE_INDEX=(0,1,2,3,4,5,7,8,9,10,11,12,13)


class RefinedContext(Context):
    def __init__(self,h,past,incumbent):
        super().__init__(h,past,incumbent)
        self.last_ranked={}

    def same_digit_orders(self,path,anchor,mask,profile):
        key=(path,anchor,mask,profile)
        if key in self.last_ranked:
            return self.last_ranked[key]
        options=[]
        old=self.original[anchor]
        for slot in MASKS[mask]:
            if path[slot]!=old[slot]:
                continue
            value=path[slot]
            row=self.board.short[slot%2]
            base=self.score(value,slot,path,row.index(value))[profile]
            suffixes={n%100 for n in path}
            for index,n in enumerate(row):
                if n%10!=value%10 or n%100 in suffixes or not compatible(n,path[slot-1]):
                    continue
                if slot<3 and not compatible(n,path[slot+1]):
                    continue
                refined=path[:slot]+(n,)+path[slot+1:]
                validate(self.board,path[0],refined)
                priority=self.score(n,slot,path,index)[profile]-base
                options.append((priority,refined,tally(refined,self.winner)))
        options.sort(key=lambda item:(-item[0],((sum(item[1])+self.board.seed)//101)%65521))
        result=tuple(options[:12])
        if len(self.last_ranked)<192:
            self.last_ranked[key]=result
        return result

    def refine(self,base,step):
        path,score=self.choose(base)
        mask,profile,cutoff,gate,width=step
        seed=(self.board.seed^0x285A8197)*0xE130279
        if (seed>>18)%100>=gate:
            return path,score
        ranked=self.same_digit_orders(path,base[0],mask,profile)
        if not ranked or ranked[0][0]<cutoff:
            return path,score
        count=min(width,len(ranked))
        while ranked[count-1][0]<cutoff:
            count-=1
        _,path,score=ranked[(seed>>31)%count]
        return path,score


def evaluate(base,step,panels,with_trace=False):
    digest_state=hashlib.sha256()
    stats=[]
    traces=[]
    for panel in panels:
        accum=[0]*6
        latest=[0]*6
        for ctx in panel:
            path,score=ctx.refine(base,step)
            digest_state.update(b"".join(n.to_bytes(3,"big") for n in path))
            for i,n in enumerate(score):
                accum[i]+=n
                if ctx.round==345:
                    latest[i]+=n
            if with_trace and score[3]:
                slot=path.index(ctx.winner)
                traces.append(dict(round=ctx.round,seed=ctx.seed,number=f"{ctx.winner:06d}",issued=slot+1,
                    raw=ctx.board.raw[slot%2].index(ctx.winner)+1,short=ctx.board.short[slot%2].index(ctx.winner)+1))
        stats.append(dict(contexts=len(panel),scores=dict(zip(METRICS,accum,strict=True)),
                          latest=dict(zip(METRICS,latest,strict=True))))
    return dict(base=base,step=step,panels=stats,fingerprint=digest_state.hexdigest(),exact_trace=traces)


def main():
    summary=json.loads((HERE/"summary.json").read_bytes())
    plan=json.loads((HERE/"plan.json").read_bytes())
    assert digest(HERE/"search-results.jsonl")==summary["result_sha256"]
    assert all(digest(HERE/name)==sha for name,sha in summary["sources"].items())
    last=json.loads((PRIOR/"search-results.json").read_bytes())
    extra_results=json.loads((PRIOR/"additional-results.json").read_bytes())
    _,frozen,_,nums=core.load_inputs()
    incumbent=search.Strategy(**last["selected"]["most_multiple"]["summary"]["rule"])
    panel_a=[RefinedContext(search.HistoryBoard(r,s,b[0],nums[r-1]),nums[:r-1],incumbent)
             for r,s,b in REF.read_boards(frozen,nums)]
    path=PRIOR/"extra-frozen.bin.gz"
    assert digest(path)==extra_results["archive_sha256"]
    panel_b=[RefinedContext(h,nums[:h.round-1],incumbent) for h in extra.read_extra(path,extra_results["seeds"],nums)]
    panels=[panel_a,panel_b]
    metrics=panel_baselines(panels)
    assert metrics==summary["baselines"]
    current=metrics[1]
    limits=[b["scores"] for b in current]
    options={}
    with (HERE/"search-results.jsonl").open() as f:
        next(f)
        for line in f:
            row=json.loads(line)
            if all(observed["scores"][k]>=limit[k] for observed,limit in zip(row["panels"],limits,strict=True)
                   for k in ("multi","any")):
                options[row["fingerprint"]]=row
    def total(row,keys):
        a,b=[v["scores"] for v in row["panels"]]
        return tuple(2*a[k]+b[k] for k in keys)
    bases={}
    for row in [*summary["best"].values(),
                *sorted(options.values(),key=lambda v:total(v,("multi","sixth","any")),reverse=True)[:40],
                *sorted(options.values(),key=lambda v:total(v,("sixth","multi","any")),reverse=True)[:40]]:
        bases[row["fingerprint"]]=tuple(row["config"])
    configs=[(b,m,s,c,g,w) for b in bases.values() for m in range(len(MASKS)) for s in PROFILE_INDEX
             for c in CUTS for g in CHANCES for w in WIDTHS]
    random.Random(34579337).shuffle(configs)
    start=monotonic()
    budget=max(0,plan["seconds"]-summary["elapsed"])
    observed=set()
    qualified=0
    tested=0
    selected={}
    with (HERE/"refine-results.jsonl").open("x") as f:
        f.write(json.dumps(dict(bases=len(bases),profiles=PROFILES,baseline=current,source_sha256=digest(Path(__file__)),
                                plan_sha256=digest(HERE/"refine-plan.json")),separators=(",",":"))+"\n")
        for base,*step in configs:
            if monotonic()-start>=budget:
                break
            tested+=1
            value=evaluate(base,step,panels)
            h=value["fingerprint"]
            if h not in observed:
                observed.add(h)
                f.write(json.dumps(value,separators=(",",":"))+"\n")
                snapshots=[panel["scores"] for panel in value["panels"]]
                a,b=snapshots
                if target(value,current):
                    qualified+=1
                    item=selected.get("top")
                    order=("multi","sixth","any")
                    if item is None or total(value,order)>total(item,order):
                        selected["top"]=value
                if a["first"]>=limits[0]["first"] and a["sixth"]>=limits[0]["sixth"] and b["sixth"]>=limits[1]["sixth"] and a["multi"]>0 and b["multi"]>0:
                    for label,order in (("multiple",("multi","sixth","any")),("sixth",("sixth","any","multi")),
                                        ("coverage",("any","multi","sixth"))):
                        item=selected.get(label)
                        if item is None or total(value,order)>total(item,order):
                            selected[label]=value
            if tested%250==0:
                f.flush()
                os.fsync(f.fileno())
                print(f"{monotonic()-start:.0f}초 · 추가 {tested}개 · 서로 다른 결과 {len(observed)}개",flush=True)
    elapsed=monotonic()-start
    result=dict(tested=tested,distinct=len(observed),elapsed=elapsed,total_seconds=elapsed+summary["elapsed"],
                qualified=qualified,best={key:evaluate(row["base"],row["step"],panels,with_trace=True)
                                          for key,row in selected.items()},
                first_summary_sha256=digest(HERE/"summary.json"),results_sha256=digest(HERE/"refine-results.jsonl"),
                code_sha256=digest(Path(__file__)))
    with (HERE/"refine-summary.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print("완료",tested,len(observed),round(elapsed,2),qualified,flush=True)
    for label,row in result["best"].items(): print(label,row,flush=True)


if __name__=="__main__":
    main()
