"""Replay only issuance against two sealed sets of candidate pools."""
from collections import Counter
from functools import lru_cache
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import random
from struct import Struct

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"55837-raw-short-345"
SPEC=importlib.util.spec_from_file_location("pension_stage_replay",PRIOR/"replay.py")
REPLAY=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPLAY)
digest=REPLAY.digest
END=345
FIRST=157
SALT=0x6229D44E034A208F
OFFSET=(0,104729,32452843)
METHODS=("uniform","soft78","strong78","long156","recent26","trend","rare",
         "tens","unique","mix","less_repeated","remaining")
SCOPES={"all":lambda r,s:True, "late":lambda r,s:r>=280, "seed1":lambda r,s:s==1,
        "new":lambda r,s:r>=342, "345":lambda r,s:r==345}


class JavaRandom:
    multiplier=0x5DEECE66D
    mask=(1<<48)-1

    def __init__(self,seed):
        self.state=(seed^self.multiplier)&self.mask

    def next31(self):
        self.state=(self.state*self.multiplier+11)&self.mask
        return self.state>>17

    def bounded(self,n):
        if n&(n-1)==0:
            return (n*self.next31())>>31
        bits=self.next31()
        while bits-bits%n+n-1>=1<<31:
            bits=self.next31()
        return bits%n


def choose(items,weights,rng):
    x=rng.bounded(sum(weights))
    for value,weight in zip(items,weights,strict=True):
        x-=weight
        if x<0:
            return value
    raise ArithmeticError("추첨 가중치 합계 불일치")


def read_nums(file,expected):
    n=Struct(">H").unpack(file.read(2))[0]
    assert n==expected
    raw=file.read(3*n)
    assert len(raw)==3*n
    return tuple(int.from_bytes(raw[i:i+3],"big") for i in range(0,3*n,3))


@lru_cache(maxsize=2048)
def digits(n):
    return f"{n:06d}"


def compatible(n,opponent):
    return n%10!=opponent%10 and sum(a!=b for a,b in zip(digits(n),digits(opponent)))>=3


class DrawSignals:
    def __init__(self,past):
        self.last=[22+36//2]*10
        for age,num in enumerate(past[-36:][::-1]):
            digit=num%10
            self.last[digit]=min(self.last[digit],22+age//2)
        self.short=Counter(n%100 for n in past[-26:])
        self.middle=Counter(n%100 for n in past[-78:])
        self.long=Counter(n%100 for n in past[-156:])


class CandidateBoard:
    def __init__(self,raw,short,reference,signals,seed):
        self.raw=raw
        self.short=short
        self.reference=reference
        self.signals=signals
        self.seed=seed
        self.compatibility=({}, {})
        self.repeats=tuple(Counter(n%100 for n in bucket) for bucket in short)

    def eligible(self,type_id,issued):
        options=self.short[type_id]
        if not issued:
            return options
        opponent=issued[-1]
        cached=self.compatibility[type_id]
        if opponent not in cached:
            cached[opponent]=tuple(n for n in options if compatible(n,opponent))
        suffixes={n%100 for n in issued[-3:]}
        uses=Counter(n%10 for n in issued)
        remaining=[n for n in cached[opponent] if n%100 not in suffixes and n not in issued]
        if not remaining:
            return ()
        minimum=min(uses[n%10] for n in remaining)
        return tuple(n for n in remaining if uses[n%10]==minimum)

    def within(self,method,choices,issued,type_id,rng):
        s=self.signals
        if method=="unique":
            groups={}
            for n in choices:
                groups.setdefault(n%100,[]).append(n)
            keys=list(groups)
            suffix=keys[rng.bounded(len(keys))]
            options=groups[suffix]
            return options[rng.bounded(len(options))]

        weights=[]
        used_tens=Counter(n//10%10 for n in issued)
        for n in choices:
            suffix=n%100
            recent=s.short[suffix]
            middle=s.middle[suffix]
            long=s.long[suffix]
            if method=="baseline": weight=12+10*middle
            elif method=="uniform": weight=1
            elif method=="soft78": weight=20+4*middle
            elif method=="strong78": weight=8+24*middle
            elif method=="long156": weight=16+5*long
            elif method=="recent26": weight=18+12*recent
            elif method=="trend": weight=max(8,24+5*(3*recent-middle))
            elif method=="rare": weight=12+32//(1+middle)
            elif method=="tens": weight=max(1,(12+10*middle)//(1+used_tens[n//10%10]))
            elif method=="mix": weight=12+4*long+10*recent
            elif method=="less_repeated": weight=max(1,(12+10*middle)//self.repeats[type_id][suffix])
            elif method=="remaining":
                if len(issued)==3:
                    weight=12+10*middle
                else:
                    future={x%10 for x in self.eligible(1-type_id,issued+[n])}
                    weight=12+3*len(future)
            else:
                raise ValueError(method)
            weights.append(weight)
        return choose(choices,weights,rng)

    def issue(self,method,slots):
        issued=[]
        for slot in range(1,5):
            type_id=(slot-1)%2
            eligible=self.eligible(type_id,issued)
            if not eligible:
                break
            rng=JavaRandom((self.seed+16+slot)^SALT)
            ends=sorted({n%10 for n in eligible})
            digit=choose(ends,[self.signals.last[d] for d in ends],rng)
            choices=[n for n in eligible if n%10==digit]
            chosen=self.within(method if slot in slots else "baseline",choices,issued,type_id,rng)
            issued.append(chosen)
        return issued


def read_boards(frozen,history):
    with gzip.open(frozen,"rb") as file:
        for r in range(FIRST,END+1):
            signals=DrawSignals(history[:r-1])
            for seed in range(1,4):
                assert Struct(">HB").unpack(file.read(3))==(r,seed-1)
                seed_base=(0x145B2+r*1_000_003+OFFSET[seed-1])*32
                boards=[]
                for arm in range(4):
                    raw,short=[],[]
                    for _ in range(2):
                        raw.append(read_nums(file,250))
                        short.append(read_nums(file,50))
                    reference=read_nums(file,4)
                    if arm<2:
                        boards.append(CandidateBoard(raw,short,reference,signals,seed_base))
                yield r,seed,boards
        assert file.read(1)==b""


def evaluate_metrics(numbers,winner):
    return {"complete":len(numbers)==4,"regular":any(n%10==winner%10 for n in numbers),
            "sixth":any(n%100==winner%100 for n in numbers),
            "fifth":any(n%1000==winner%1000 for n in numbers),"exact":winner in numbers,
            "seventh":any(n%10==winner%10 and n%100!=winner%100 for n in numbers)}


def exact_trace(board,r,s,issued,winner):
    if winner not in issued:
        return None
    i=issued.index(winner)
    t=i%2
    return dict(round=r,seed=s,number=f"{winner:06d}",raw=board.raw[t].index(winner)+1,
                short=board.short[t].index(winner)+1,issue=i+1)


def summarize(frame):
    return {name:{key:sum(row["metrics"][key] and row["metrics"]["complete"] for row in frame if valid(row["round"],row["seed"]))
                  for key in ("complete","regular","sixth","seventh","fifth","exact")} for name,valid in SCOPES.items()}


def paired(frame,base,metric):
    change=Counter()
    for a,b in zip(frame,base,strict=True):
        assert (a["round"],a["seed"])==(b["round"],b["seed"])
        av=a["metrics"][metric] and a["metrics"]["complete"]
        bv=b["metrics"][metric] and b["metrics"]["complete"]
        change[a["round"]]+=av-bv
    days=[change[r]/3 for r in range(FIRST,END+1)]
    rng=random.Random(345161)
    s=sorted(sum(rng.choices(days,k=len(days)))/len(days) for _ in range(4000))
    return dict(delta=sum(days)/len(days),interval95=[s[100],s[3899]])


def run():
    frozen=PRIOR/"frozen.bin.gz"
    archived=json.loads((PRIOR/"generation.json").read_bytes())
    assert digest(frozen)==archived["frozen_sha256"]
    old=json.loads((PRIOR/"results.json").read_bytes())
    plan=json.loads((HERE/"plan.json").read_bytes())
    assert len(plan["strategies"])==len(METHODS)
    policies=[dict(id=0,method="baseline",weight="기준 발급",window="기준 발급",slots=[])]
    for method,label in zip(METHODS,plan["strategies"],strict=True):
        for scope in plan["slots"]:
            policies.append(dict(id=len(policies),method=method,weight=label,window=scope["label"],slots=scope["slots"]))
    history=[int(v[1]) for _,v in sorted(REPLAY.draws().items())]
    frames=[[[] for _ in policies] for _ in range(2)]
    exact_available=[[0,0] for _ in range(2)]
    for r,seed,boards in read_boards(frozen,history):
        winner=history[r-1]
        for source,board in enumerate(boards):
            exact_available[source][0]+=any(winner in pool for pool in board.raw)
            exact_available[source][1]+=any(winner in pool for pool in board.short)
            for policy in policies:
                issued=board.issue(policy["method"],policy["slots"])
                if policy["id"]==0:
                    assert issued==list(board.reference), (source,r,seed)
                frames[source][policy["id"]].append(dict(round=r,seed=seed,issued=issued,
                    metrics=evaluate_metrics(issued,winner),trace=exact_trace(board,r,seed,issued,winner)))
    result={}
    for source,name in enumerate(("55837","원본만")):
        baseline=frames[source][0]
        baseline_scores=summarize(baseline)["all"]
        old_record=old["results"]["기준" if source==0 else "원본만"]["full"]["any_hit"]
        assert all(baseline_scores[k]==old_record[k] for k in old_record)
        cases=[dict(policy,**summarize(frame),trace=[row["trace"] for row in frame if row["trace"]])
               for policy,frame in zip(policies,frames[source],strict=True)]
        def ranking(case):
            v=case["all"]
            return v["sixth"],v["regular"],v["exact"],v["fifth"],-case["id"]
        useful=[c for c in cases[1:] if c["all"]["complete"]==567 and c["all"]["regular"]>=baseline_scores["regular"]
                and c["all"]["sixth"]>baseline_scores["sixth"]]
        passed=sorted((c for c in useful if c["all"]["exact"]),key=ranking,reverse=True)
        best=max(useful,key=ranking,default=None)
        show=[c for c in [best,*passed[:3]] if c is not None]
        for item in show:
            item["paired"]={metric:paired(frames[source][item["id"]],baseline,metric) for metric in ("sixth","regular")}
        result[name]=dict(cases=cases,qualified=[c["id"] for c in passed],improved=[c["id"] for c in sorted(useful,key=ranking,reverse=True)],
                          best6=best["id"] if best else None,jackpot_stage=exact_available[source])
        print(name,"기준",baseline_scores,"후보",len(useful),"두 목표 충족",[c["id"] for c in passed])
        if show:
            for item in {v["id"]:v for v in show}.values():
                print(item["id"],item["weight"],item["window"],item["all"],item["late"],item["345"],item["trace"],item["paired"])
    detail=HERE/"issued.jsonl.gz"
    with gzip.open(detail,"xt",compresslevel=4) as out:
        for source,candidates in enumerate(frames):
            for i,rows in enumerate(candidates):
                for row in rows:
                    out.write(json.dumps(dict(source=source,id=i,**row),ensure_ascii=False,separators=(",",":"))+"\n")
    with (HERE/"results.json").open("x") as out:
        json.dump(dict(contexts=567,variants=len(policies)-1,results=result,
                       frozen_sha256=digest(frozen),plan_sha256=digest(HERE/"plan.json"),
                       issued_sha256=digest(detail),scorer_sha256=digest(Path(__file__))),out,ensure_ascii=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    run()
