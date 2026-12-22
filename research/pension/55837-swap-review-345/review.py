"""Search pair creation, movement and removal without reranking frozen candidate pools."""
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import sys
from time import monotonic

HERE=Path(__file__).resolve().parent
SWAP=HERE.parent/"55837-pair-replace-345"
PAIR=HERE.parent/"55837-one-pair-345"
SPEC=importlib.util.spec_from_file_location("previous_replacement",SWAP/"run.py")
PREVIOUS=importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name]=PREVIOUS
SPEC.loader.exec_module(PREVIOUS)
REF=PREVIOUS.REF
digest=PREVIOUS.digest
METRICS=PREVIOUS.METRICS
MASKS=PREVIOUS.MASKS
MODES=("쌍 만들기","쌍 옮기기","쌍 해제","끝자리 그대로","쌍 선택과 번호 교체")
FEATURES=("끝 두 자리 장기 빈도","최근 26회 흐름","최근 빈도 차이","끝 한 자리 장기 분포",
          "끝 한 자리 출현 간격","십의 자리 분산","끝 두 자리 저빈도","최근 78회",
          "혼합 기간과 앞자리 분산","끝 세 자리 장기 빈도","짝의 두 번호 합산","후보 균등")
CUTS=(-25,-15,-8,0,4,9,15,24)
SIGNALS=(10,20,30,40,55,70,85,100)
WIDTHS=(1,2,3,5,8,12)
FAMILIES=(0,1,2,3,4)


def weights_for(n,others,history):
    end=n%10
    tail=n%100
    mid=history.signals.middle[tail]
    recent=history.signals.short[tail]
    long=history.signals.long[tail]
    return (
        5*long,
        6*recent+2*mid,
        6*(3*recent-mid),
        history.long_end[end]+3*long,
        2*history.signals.last[end]+2*mid,
        18-4*sum(x//10%10==n//10%10 for x in others)+2*mid,
        36//(1+mid)+2*recent,
        6*mid,
        4*long+3*recent-5*sum(n//10000==v//10000 for v in others),
        20//(1+history.triplets[n%1000])+3*long,
        4*mid+sum(2*history.signals.middle[v%100] for v in others if v%10==end),
        0,
    )


class Board:
    def __init__(self,context,incumbent,old_spec,past,seed_label):
        self.previous=PREVIOUS.Context(context,past,incumbent)
        self.board=context.board
        self.seed=seed_label
        self.round=context.round
        self.winner=context.winner
        self.reference=self.previous.choose(old_spec)[0]
        self.reference_metrics=PREVIOUS.tally(self.reference,self.winner)
        self.default_metrics=self.previous.baseline[0]
        self.signals=context.board.signals
        self.long_end=tuple(sum(self.signals.long[t] for t in range(d,100,10)) for d in range(10))
        self.triplets=Counter(n%1000 for n in past[-156:])
        self.swaps=self.options()
        self.cache={}
        self.entropy=(self.board.seed^0x59A671FD9)*0xE21A7C71
        self.empty=(self.reference,self.reference_metrics)
        self.default=self.board.reference

    def options(self):
        path=self.reference
        previous_pair=len({n%10 for n in path})==3
        result=[]
        for slot in (1,2,3):
            after=path[slot+1] if slot<3 else None
            others=path[:slot]+path[slot+1:]
            prior_end=path[slot]%10
            before=weights_for(path[slot],others,self)
            used={n%100 for n in path}
            for n in self.board.short[slot%2]:
                if n%100 in used or not PREVIOUS.compatible(path[slot-1],n):
                    continue
                if after is not None and not PREVIOUS.compatible(n,after):
                    continue
                issue=path[:slot]+(n,)+path[slot+1:]
                repeated=Counter(v%10 for v in issue)
                if len(repeated)<3 or max(repeated.values())>2:
                    continue
                pair=len(repeated)==3
                if n%10==prior_end: kind=3
                elif pair and previous_pair: kind=1
                elif pair: kind=0
                elif previous_pair: kind=2
                else:
                    continue
                PREVIOUS.validate(self.board,path[0],issue)
                after_weights=weights_for(n,others,self)
                quality=tuple(a-b for a,b in zip(after_weights,before,strict=True))
                result.append((kind,slot,quality,issue,PREVIOUS.tally(issue,self.winner)))
        return tuple(result)

    def ranked(self,mode,mask,measure):
        key=(mode,mask,measure)
        if key not in self.cache:
            options=[q for q in self.swaps if q[1] in MASKS[mask] and (q[0]==mode or mode==4 and q[0]!=2)]
            options.sort(key=lambda a:(-a[2][measure],((sum(a[3])+self.board.seed)//57)%65521))
            result=tuple((q[2][measure],q[3],q[4]) for q in options[:12])
            if len(self.cache)<224:
                self.cache[key]=result
            return result
        return self.cache[key]

    def choose(self,rule):
        mode,mask,style,cut,rate,width=rule
        if (self.entropy>>17)%100>=rate:
            return self.empty
        ranked=self.ranked(mode,mask,style)
        if not ranked or ranked[0][0]<cut:
            return self.empty
        size=min(len(ranked),width)
        while ranked[size-1][0]<cut:
            size-=1
        _,numbers,score=ranked[(self.entropy>>34)%size]
        return numbers,score


def board_sets():
    prior_summary=json.loads((SWAP/"summary.json").read_bytes())
    prior_confirmation=json.loads((SWAP/"confirmation.json").read_bytes())
    old_extra=json.loads((PAIR/"additional-results.json").read_bytes())
    assert digest(SWAP/"summary.json")==prior_confirmation["summary_sha256"]
    previous=prior_summary["best"]["top"]
    assert previous["config"]==prior_confirmation["candidates"]["replace_top"]["config"]
    assert digest(PAIR/"extra-frozen.bin.gz")==old_extra["archive_sha256"]
    assert digest(SWAP/"confirmation-frozen.bin.gz")==prior_confirmation["archive_sha256"]
    last_search=json.loads((PAIR/"search-results.json").read_bytes())
    _,frozen,_,nums=PREVIOUS.core.load_inputs()
    incumbent=PREVIOUS.search.Strategy(**last_search["selected"]["most_multiple"]["summary"]["rule"])
    paths=(
        (PAIR/"extra-frozen.bin.gz",old_extra["seeds"]),
        (SWAP/"confirmation-frozen.bin.gz",prior_confirmation["offsets"]),
    )
    configs=tuple(previous["config"])
    discovery=[[Board(PREVIOUS.search.HistoryBoard(r,s,boards[0],nums[r-1]),incumbent,configs,nums[:r-1],s)
                for r,s,boards in REF.read_boards(frozen,nums)]]
    for file,seeds in paths:
        discovery.append([Board(h,incumbent,configs,nums[:h.round-1],h.seed_index)
                          for h in PREVIOUS.extra.read_extra(file,seeds,nums)])
    assert [len(panel) for panel in discovery]==[567,1134,567]
    baseline=references(discovery)
    expected=previous["panels"]+prior_confirmation["candidates"]["replace_top"]["panels"]
    assert all(a["scores"]==b["scores"] for a,b in zip(baseline,expected,strict=True))
    return discovery,incumbent,configs,nums


def references(panels,original=False):
    result=[]
    for panel in panels:
        getter=(lambda ctx:ctx.default_metrics) if original else (lambda ctx:ctx.reference_metrics)
        totals=[sum(getter(ctx)[i] for ctx in panel) for i in range(len(METRICS))]
        result.append(dict(contexts=len(panel),scores=dict(zip(METRICS,totals,strict=True))))
    return result


def evaluate(rule,panels,trace=False):
    finger=hashlib.sha256()
    results=[]
    for panel in panels:
        counts=[0]*6
        today=[0]*6
        traces=[]
        for c in panel:
            path,outcome=c.choose(rule)
            finger.update(b"".join(n.to_bytes(3,"big") for n in path))
            for i,x in enumerate(outcome):
                counts[i]+=x
                if c.round==345:
                    today[i]+=x
            if trace and outcome[3]:
                index=path.index(c.winner)
                traces.append(dict(round=c.round,seed=c.seed,number=f"{c.winner:06d}",position=index+1,
                    raw=c.board.raw[index%2].index(c.winner)+1,short=c.board.short[index%2].index(c.winner)+1))
        results.append(dict(contexts=len(panel),scores=dict(zip(METRICS,counts,strict=True)),
                            today=dict(zip(METRICS,today,strict=True)),trace=traces))
    return dict(rule=rule,panels=results,fingerprint=finger.hexdigest())


def total(row,k):
    p=[x["scores"][k] for x in row["panels"]]
    return 2*p[0]+p[1]+2*p[2]


def qualifies(row,baseline):
    panels=[p["scores"] for p in row["panels"]]
    targets=[p["scores"] for p in baseline]
    return panels[0]["first"]>=targets[0]["first"] and all(
        a[k]>=b[k] for a,b in zip(panels,targets,strict=True) for k in ("multi","sixth")
    ) and any(a["multi"]>b["multi"] for a,b in zip(panels,targets,strict=True))


def filter_candidates(rows,baseline):
    groups={}
    good=0
    for row in rows:
        if not qualifies(row,baseline):
            continue
        good+=1
        family=row["rule"][0]
        key=("동시 당첨",str(family))
        for label,fields in ((key,("multi","sixth","any")),("6등 이상",("sixth","multi","any")),
                             ("당첨 분포",("any","multi","sixth"))):
            best=groups.get(label)
            if best is None or tuple(total(row,k) for k in fields)>tuple(total(best,k) for k in fields):
                groups[label]=row
    best_multi=max((row for key,row in groups.items() if isinstance(key,tuple)),
                   key=lambda row:(total(row,"multi"),total(row,"sixth"),total(row,"any")),default=None)
    finalist={}
    if best_multi is not None:
        finalist["복수 당첨 상위"]=best_multi
    for label,row in groups.items():
        if row["fingerprint"] in {b["fingerprint"] for b in finalist.values()}:
            continue
        finalist[label if isinstance(label,str) else MODES[int(label[1])]]=row
    return good,finalist


def run():
    inputs=("plan.json","review.py")
    hashes={name:digest(HERE/name) for name in inputs}
    plan=json.loads((HERE/"plan.json").read_bytes())
    panels,_,_,_=board_sets()
    baseline=references(panels)
    original=references(panels,original=True)
    grid=[(family,mask,profile,cut,rate,width) for family in FAMILIES for mask in range(len(MASKS))
          for profile in range(len(FEATURES)) for cut in CUTS for rate in SIGNALS for width in WIDTHS]
    random.Random(345_773_129).shuffle(grid)
    start=monotonic()
    tested=0
    records={}
    archive=HERE/"discovery.jsonl"
    with archive.open("x") as f:
        f.write(json.dumps(dict(baseline=baseline,original=original,planned=len(grid),hashes=hashes),
                           separators=(",",":"))+"\n")
        for config in grid:
            if monotonic()-start>=plan["seconds"]:
                break
            evaluated=evaluate(config,panels)
            tested+=1
            fingerprint=evaluated["fingerprint"]
            if fingerprint not in records:
                records[fingerprint]=evaluated
                f.write(json.dumps(evaluated,separators=(",",":"))+"\n")
            if tested%1000==0:
                f.flush()
                os.fsync(f.fileno())
                print(f"{monotonic()-start:.0f}초 · {tested:,}개 설정 · {len(records):,}개 서로 다른 발급",flush=True)
    elapsed=monotonic()-start
    assert hashes=={name:digest(HERE/name) for name in inputs}
    n,selected=filter_candidates(records.values(),baseline)
    result=dict(elapsed=elapsed,tested=tested,distinct=len(records),qualified=n,baseline=baseline,original=original,
                rule_modes=MODES,features=FEATURES,masks=MASKS,hashes=hashes,archive_sha256=digest(archive),
                chosen={name:evaluate(value["rule"],panels,trace=True) for name,value in selected.items()})
    with (HERE/"summary.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print("탐색 완료",tested,len(records),round(elapsed,2),"기준 통과",n,flush=True)
    for name,item in result["chosen"].items(): print(name,item["rule"],item["panels"],flush=True)


if __name__=="__main__":
    run()
