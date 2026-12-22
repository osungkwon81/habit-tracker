"""Search legal one-ticket substitutions with durable incremental results."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import sys
from time import monotonic

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"55837-one-pair-345"
sys.path.insert(0,str(PRIOR))
import core
import extra
import search

REF=core.REF
digest=core.digest
MASKS=((1,),(2,),(3,),(1,2),(1,3),(2,3),(1,2,3))
PROFILES=("최근 26회","장기 156회","78회 빈도","최근 빈도 차이","오래 미출현",
          "십의 자리 분산","압축 순서 우선","묶음 간 앞자리 분산","끝 한 자리 장기 분포",
          "끝자리 유지 기간","짧은 구간과 긴 구간 절충","마지막 세 자리 저빈도",
          "압축 내 같은 끝 두 자리 억제","균등")
THRESHOLDS=(-28,-16,-8,0,5,10,16,24)
CHANCES=(10,20,30,40,50,65,80,100)
WIDTHS=(1,2,3,5,8,12)
METRICS=("multi","seventh","sixth","first","any","pairs")


def tally(numbers,winner):
    ends=[n%10 for n in numbers]
    count=sum(digit==winner%10 for digit in ends)
    sixth=sum(n%100==winner%100 for n in numbers)
    return count>=2,count-sixth,sixth,int(winner in numbers),count>0,len(set(ends))==3


def compatible(a,b):
    return sum(x!=y for x,y in zip(REF.digits(a),REF.digits(b)))>=3


def validate(board,initial,issued):
    ends=Counter(n%10 for n in issued)
    assert len(issued)==4 and len(set(n%100 for n in issued))==4
    assert max(ends.values())<=2 and len(ends)>=3
    assert issued[0]==initial
    assert all(n in board.short[i%2] for i,n in enumerate(issued))
    assert all(compatible(a,b) for a,b in zip(issued,issued[1:]))


class Context:
    def __init__(self,h,past,incumbent):
        self.board=h.board
        self.winner=h.winner
        self.round=h.round
        self.seed=h.seed_index
        self.incumbent=h.issue(incumbent)
        self.original=(h.board.reference,self.incumbent)
        self.baseline=[tally(path,self.winner) for path in self.original]
        self.cache={}
        self.history_tail=Counter(past[-156:])
        self.triples=Counter(n%1000 for n in past[-78:])
        self.long_end=tuple(sum(h.board.signals.long[n] for n in range(d,100,10)) for d in range(10))
        self.actual=[self.options(path) for path in self.original]

    def score(self,n,slot,path,rank):
        s=self.board.signals
        d=n%10
        suffix=n%100
        short=s.short[suffix]
        middle=s.middle[suffix]
        long=s.long[suffix]
        exposed=[v for i,v in enumerate(path) if i!=slot]
        return (
            7*short+2*middle,
            5*long,
            7*middle,
            5*(3*short-middle),
            35//(1+middle)+s.last[d],
            18-5*sum(v//10%10==n//10%10 for v in exposed)+3*middle,
            -rank//3,
            24-6*sum(v//1000//20==n//1000//20 for v in exposed)+2*long,
            self.long_end[d]+3*long,
            2*s.last[d]+3*middle,
            4*long+5*short,
            30//(1+self.triples[n%1000])+2*middle,
            20//self.board.repeats[slot%2][suffix]+3*middle,
            0,
        )

    def options(self,path):
        if len({n%10 for n in path})!=4:
            return ()
        options=[]
        for slot in (1,2,3):
            last=path[slot-1]
            following=path[slot+1] if slot<3 else None
            others={v%10 for i,v in enumerate(path) if i!=slot}
            suffixes={v%100 for v in path}
            row=self.board.short[slot%2]
            rank=row.index(path[slot])
            before=self.score(path[slot],slot,path,rank)
            for index,n in enumerate(row):
                if n%10 not in others or n%100 in suffixes:
                    continue
                if not compatible(n,last) or following is not None and not compatible(n,following):
                    continue
                next_path=path[:slot]+(n,)+path[slot+1:]
                validate(self.board,path[0],next_path)
                scores=tuple(a-b for a,b in zip(self.score(n,slot,path,index),before,strict=True))
                options.append((slot,next_path,scores,tally(next_path,self.winner)))
        return tuple(options)

    def ranked(self,anchor,mask,profile):
        key=(anchor,mask,profile)
        if key not in self.cache:
            candidates=[entry for entry in self.actual[anchor] if entry[0] in MASKS[mask]]
            candidates.sort(key=lambda a:(-a[2][profile],((a[1][a[0]]+self.board.seed)//67)%65521))
            self.cache[key]=tuple((row[2][profile],row[1],row[3]) for row in candidates[:12])
        return self.cache[key]

    def choose(self,config):
        anchor,mask,profile,threshold,chance,width=config
        v=(self.board.seed^0x7A638347)*0xE120FC1
        if (v>>17)%100>=chance:
            return self.original[anchor],self.baseline[anchor]
        ranked=self.ranked(anchor,mask,profile)
        if not ranked or ranked[0][0]<threshold:
            return self.original[anchor],self.baseline[anchor]
        count=min(len(ranked),width)
        while ranked[count-1][0]<threshold:
            count-=1
        _,issued,metrics=ranked[(v>>33)%count]
        return issued,metrics


def evaluate(config,panels,with_trace=False):
    stats=[]
    digest_state=hashlib.sha256()
    detail=[]
    for panel in panels:
        total=[0]*6
        latest=[0]*6
        for c in panel:
            path,measure=c.choose(config)
            digest_state.update(b"".join(n.to_bytes(3,"big") for n in path))
            for i,n in enumerate(measure):
                total[i]+=n
                if c.round==345:
                    latest[i]+=n
            if with_trace and measure[3]:
                i=path.index(c.winner)
                detail.append(dict(round=c.round,seed=c.seed,number=f"{c.winner:06d}",issued=i+1,
                                   raw=c.board.raw[i%2].index(c.winner)+1,short=c.board.short[i%2].index(c.winner)+1))
        stats.append(dict(contexts=len(panel),scores=dict(zip(METRICS,total,strict=True)),
                          latest=dict(zip(METRICS,latest,strict=True))))
    return dict(config=config,panels=stats,fingerprint=digest_state.hexdigest(),exact_trace=detail)


def panel_baselines(panels):
    values=[]
    for anchor in (0,1):
        out=[]
        for panel in panels:
            counts=[sum(c.baseline[anchor][i] for c in panel) for i in range(len(METRICS))]
            out.append(dict(contexts=len(panel),scores=dict(zip(METRICS,counts,strict=True))))
        values.append(out)
    return values


def target(row,current):
    before,after=[p["scores"] for p in row["panels"]]
    a,b=[p["scores"] for p in current]
    return (before["first"]>=a["first"] and
            all(v[k]>=base[k] for v,base in ((before,a),(after,b)) for k in ("multi","sixth","any"))
            and any(v[k]>base[k] for v,base in ((before,a),(after,b)) for k in ("multi","sixth")))


def choose_results(cases,current):
    good=[]
    qualifies=[]
    a,b=[p["scores"] for p in current]
    for row in cases:
        x,y=[p["scores"] for p in row["panels"]]
        if x["first"]>=a["first"] and x["sixth"]>=a["sixth"] and y["sixth"]>=b["sixth"] and x["multi"]>0 and y["multi"]>0:
            good.append(row)
        if target(row,current):
            qualifies.append(row)
    def scaled(row,key):
        x,y=(p["scores"][key] for p in row["panels"])
        return 2*x+y
    def both(row,fields):
        return tuple(scaled(row,k) for k in fields)
    return dict(
        qualified=len(qualifies),
        tradeoffs=len(good),
        top=max(qualifies,key=lambda row:both(row,("multi","sixth","any")),default=None),
        multiple=max(good,key=lambda row:both(row,("multi","sixth","any")),default=None),
        coverage=max(good,key=lambda row:both(row,("any","sixth","multi")),default=None),
        sixth=max(good,key=lambda row:both(row,("sixth","multi","any")),default=None),
    )


def run():
    plan=json.loads((HERE/"plan.json").read_bytes())
    _,frozen,_,nums=core.load_inputs()
    last=json.loads((PRIOR/"search-results.json").read_bytes())
    last_extra=json.loads((PRIOR/"additional-results.json").read_bytes())
    extra_frozen=PRIOR/"extra-frozen.bin.gz"
    assert digest(extra_frozen)==last_extra["archive_sha256"]
    assert digest(PRIOR/"search-results.json")==last_extra["input_sha256"]
    incumbent=search.Strategy(**last["selected"]["most_multiple"]["summary"]["rule"])
    panel_a=[Context(search.HistoryBoard(r,s,boards[0],nums[r-1]),nums[:r-1],incumbent)
             for r,s,boards in REF.read_boards(frozen,nums)]
    panel_b=[Context(h,nums[:h.round-1],incumbent) for h in extra.read_extra(extra_frozen,last_extra["seeds"],nums)]
    panels=[panel_a,panel_b]
    metrics=panel_baselines(panels)
    for index,key in enumerate(("original","additional")):
        expected=last_extra["selected"]["most_multiple"][key]["all"]
        seen=metrics[1][index]["scores"]
        assert all(seen[field]==expected[field] for field in ("multi","seventh","sixth","any","pairs"))
        assert seen["first"]==expected["exact"]
    grids=[(a,m,p,t,g,w) for a in range(2) for m in range(len(MASKS)) for p in range(len(PROFILES))
           for t in THRESHOLDS for g in CHANCES for w in WIDTHS]
    random.Random(345761).shuffle(grids)
    start=monotonic()
    representatives={}
    tested=0
    output=HERE/"search-results.jsonl"
    with output.open("x") as f:
        f.write(json.dumps(dict(total_plan=len(grids),baseline=metrics,source_sha256=digest(Path(__file__)),
                                plan_sha256=digest(HERE/"plan.json"),initial_sha256=digest(frozen),
                                extra_sha256=digest(extra_frozen)),separators=(",",":"))+"\n")
        for config in grids:
            if monotonic()-start>=plan["seconds"]:
                break
            row=evaluate(config,panels)
            tested+=1
            if row["fingerprint"] not in representatives:
                representatives[row["fingerprint"]]=row
                f.write(json.dumps(row,separators=(",",":"))+"\n")
            if tested%250==0:
                f.flush()
                os.fsync(f.fileno())
                print(f"{monotonic()-start:.0f}초 · {tested}개 비교 · 서로 다른 결과 {len(representatives)}개",flush=True)
    elapsed=monotonic()-start
    selected=choose_results(representatives.values(),metrics[1])
    result=dict(tested=tested,distinct=len(representatives),elapsed=elapsed,baselines=metrics,
                profiles=PROFILES,masks=MASKS,result_sha256=digest(output),
                sources={name:digest(HERE/name) for name in ("run.py","plan.json")},
                qualified=selected.pop("qualified"),tradeoffs=selected.pop("tradeoffs"),best={})
    for label,row in selected.items():
        if row is not None:
            result["best"][label]=evaluate(row["config"],panels,with_trace=True)
    with (HERE/"summary.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    print("완료",tested,len(representatives),round(elapsed,2),result["qualified"],flush=True)
    for name,row in result["best"].items(): print(name,row,flush=True)


if __name__=="__main__":
    run()
