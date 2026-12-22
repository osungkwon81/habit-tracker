"""Check the frozen generation paths and calculate round-level exploratory results."""
from collections import Counter
import gzip
import json
import random
from struct import Struct

from replay import HERE, PRIOR, digest, draws

LABELS=("기준","원본만","압축만","원본+압축")
TYPES=("출현형","미출현 혼합형")
STAGES=("원본","압축","최종")


def numbers(file,n):
    size=Struct(">H").unpack(file.read(2))[0]
    assert size==n
    b=file.read(3*size)
    assert len(b)==3*size
    return tuple(int.from_bytes(b[i:i+3],"big") for i in range(0,len(b),3))


def distance(a,b):
    return sum(x!=y for x,y in zip(f"{a:06d}",f"{b:06d}"))


def measure(items,actual):
    at_least_7=sum(n%10==actual%10 for n in items)
    at_least_6=sum(n%100==actual%100 for n in items)
    return dict(seventh=at_least_7-at_least_6,sixth=at_least_6,regular=at_least_7,
                fifth=sum(n%1000==actual%1000 for n in items),exact=items.count(actual),
                last_one=len({n%10 for n in items}),last_two=len({n%100 for n in items}))


def check_arm(arm,pools,issued,previous):
    for type_id,(raw,short) in enumerate(pools):
        assert len(set(raw))==250 and len(set(short))==50
        assert all(n<1_000_000 and n not in previous for n in raw)
        assert set(short)<=set(raw)
        if type_id==1:
            assert all(distance(n,issued[0])>=3 for n in raw)
            if arm&1==0:
                assert all(n%10!=issued[0]%10 for n in raw)
        if arm&1:
            endings=Counter(n%100 for n in raw)
            assert len(endings)==100 and set(endings.values())=={2,3}
        if arm&2:
            assert len({n%100 for n in short})==min(50,len({n%100 for n in raw}))
    for slot,n in enumerate(issued):
        history=issued[:slot]
        used=Counter(x%10 for x in history)
        allowed=[x for x in pools[slot%2][1] if x not in history and x%100 not in {r%100 for r in history[-3:]}
                 and (not history or x%10!=history[-1]%10 and distance(x,history[-1])>=3)]
        assert n in allowed and used[n%10]==min(used[x%10] for x in allowed)


def read_frozen():
    path=HERE/"frozen.bin.gz"
    manifest=json.loads((HERE/"generation.json").read_bytes())
    assert digest(path)==manifest["frozen_sha256"]
    draw=draws()
    previous={int(draw[r][1]) for r in range(1,157)}
    rows=[]
    header=Struct(">HB")
    with gzip.open(path,"rb") as file:
        for r in range(157,346):
            group,actual,_=draw[r]
            actual=int(actual)
            for seed in range(3):
                assert header.unpack(file.read(3))==(r,seed)
                for arm in range(4):
                    pools=[(numbers(file,250),numbers(file,50)) for _ in TYPES]
                    issued=numbers(file,4)
                    check_arm(arm,pools,issued,previous)
                    types=[{stage:measure(items,actual) for stage,items in zip(STAGES,(*pools[t],issued[t::2]),strict=True)}
                           for t in range(len(TYPES))]
                    overlap=[len({n%100 for pool in pools for n in pool[narrow]}) for narrow in (0,1)]
                    exact=[dict(group=int(group),number=f"{n:06d}",position=slot+1,type=TYPES[slot%2],
                                raw=pools[slot%2][0].index(n)+1,short=pools[slot%2][1].index(n)+1)
                           for slot,n in enumerate(issued) if n==actual]
                    rows.append(dict(round=r,seed=seed+1,arm=arm,types=types,first_four=measure(issued,actual),
                                     suffix_union=overlap,exact=exact))
            previous.add(actual)
        assert not file.read(1)
    assert len(rows)==4*567
    return rows,manifest


def check_reference(rows,manifest):
    prior=json.loads((PRIOR/"results.json").read_bytes())
    expected=prior["details"][str(manifest["reference_case"])]["scores"]["4"]
    baseline=[r for r in rows if r["arm"]==0]
    windows={
        "common":[r for r in baseline if r["round"]<=341],
        "selection":[r for r in baseline if r["round"]<=279 and r["seed"]<3],
        "late":[r for r in baseline if 280<=r["round"]<=341 and r["seed"]<3],
        "seed3":[r for r in baseline if r["round"]<=341 and r["seed"]==3],
        "new":[r for r in baseline if 342<=r["round"]<=344],
    }
    for period,window in windows.items():
        ref=expected[period]
        assert len(window)==ref["conditions"]==ref["complete"]
        for key in ("regular","sixth","fifth","exact"):
            assert sum(r["first_four"][key] for r in window)==ref[key], (period,key)
        assert sum(r["first_four"]["regular"]>0 for r in window)==ref["any"]
        assert sum(r["first_four"]["last_one"] for r in window)==ref["distinct"]
    best=[r for r in baseline if r["round"]<=341 and r["exact"]]
    assert len(best)==1 and best[0]["round"]==309 and best[0]["seed"]==2
    assert best[0]["exact"]==[dict(group=4,number="867549",position=4,type="미출현 혼합형",raw=246,short=22)]


def aggregate(rows):
    metric_names=("seventh","sixth","regular","fifth","exact","last_one","last_two")
    n=len(rows)
    def sum_fields(items):
        return {key:sum(r[key] for r in items) for key in metric_names}
    types={}
    for t,name in enumerate(TYPES):
        types[name]={stage:sum_fields([row["types"][t][stage] for row in rows]) for stage in STAGES}
    first=[row["first_four"] for row in rows]
    hit_rates={key:sum(r[key]>0 for r in first) for key in ("seventh","sixth","regular","fifth","exact")}
    losses=Counter()
    for row in rows:
        if not any(t["원본"]["sixth"] for t in row["types"]): losses["absent_raw"]+=1
        elif not any(t["압축"]["sixth"] for t in row["types"]): losses["lost_short"]+=1
        elif not row["first_four"]["sixth"]: losses["lost_final"]+=1
        else: losses["kept_final"]+=1
    return dict(contexts=n,types=types,first_four=sum_fields(first),any_hit=hit_rates,
                two_digit_stage=dict(losses),suffix_union=[sum(r["suffix_union"][i] for r in rows) for i in range(2)],
                exact=[dict(round=r["round"],seed=r["seed"],**e) for r in rows for e in r["exact"]])


def paired(rows,arm,metric):
    first={ (r["round"],r["seed"],r["arm"]):r["first_four"][metric]>0 for r in rows }
    differences=[sum(first[(r,s,arm)]-first[(r,s,0)] for s in range(1,4))/3 for r in range(157,346)]
    rng=random.Random(34555837)
    monthly=sorted(sum(rng.choices(differences,k=len(differences)))/len(differences) for _ in range(4000))
    return dict(diff=sum(differences)/len(differences),interval95=[monthly[100],monthly[3899]])


def summarize():
    rows,manifest=read_frozen()
    check_reference(rows,manifest)
    all_results={}
    for arm,label in enumerate(LABELS):
        mine=[r for r in rows if r["arm"]==arm]
        all_results[label]=dict(full=aggregate(mine),today=aggregate([r for r in mine if r["round"]==345]),
                                checks={k:paired(rows,arm,k) for k in ("sixth","regular")})
    result=dict(contexts=567,results=all_results,verified_cases=len(rows),frozen_sha256=manifest["frozen_sha256"],
                scorer_sha256=digest(HERE/"score.py"),rows=rows)
    with (HERE/"results.json").open("x") as out:
        json.dump(result,out,ensure_ascii=False,separators=(",",":"))
        out.write("\n")
    for label,value in all_results.items():
        full=value["full"]
        print(label,full["any_hit"],full["two_digit_stage"],full["first_four"],value["checks"])
        print("  345회",value["today"]["any_hit"],value["today"]["two_digit_stage"],value["today"]["types"])


if __name__=="__main__":
    summarize()
