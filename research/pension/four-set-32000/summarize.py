"""Compare four-set frequency and exact hits with 585, preserving five-set results."""
import gzip
from html import escape
import json
import random
from pathlib import Path
from struct import Struct

from replay import HERE,PRIOR,digest

BLOCKS={"common":555,"selection":246,"late":124,"seed3":185,"new":9}
ARMS=range(1,32001)
REF={32001:"557번",32002:"585번",32003:"6918번"}
SIZES=(4,5)
SCOPES={
    "common":(range(157,342),(0,1,2)),
    "late":(range(280,342),(0,1)),
    "seed3":(range(157,342),(2,)),
}


def metrics(values):
    result={}
    i=0
    for limit in SIZES:
        result[str(limit)]={}
        for block,n in BLOCKS.items():
            regular,any_hit,sixth,fifth,exact,bonus,distinct,complete=values[i:i+8]
            i+=8
            result[str(limit)][block]=dict(conditions=n,complete=complete,regular=regular,
                                           regular_mean=regular/n,any=any_hit,any_rate=any_hit/n,
                                           sixth=sixth,fifth=fifth,exact=exact,bonus=bonus,distinct_tail_mean=distinct/n)
    return result


def family(i):
    return 0 if i<=12000 else 1 if i<=24000 else 2


def choice_specs(plan,i):
    f=family(i)
    spec=plan["design"][f]
    key=i-spec["start"]
    short_block=spec["forecasts"]*spec["methods"]
    return [spec["name"],plan["raw"][f][key//(10*short_block)],
            plan["short"][f][key%(10*short_block)//short_block],
            plan["forecasts"][key%short_block//spec["methods"]],
            plan["methods"][key%spec["methods"]]]


def paired(hits,arm,ref,limit,block):
    rounds,seeds=SCOPES[block]
    def count(values): return values&15 if limit==4 else values>>4
    day=[]
    for r in rounds:
        differences=[]
        for s in seeds:
            offset=((r-157)*3+s)*32003-1
            differences.append(count(hits[offset+arm])-count(hits[offset+ref]))
        day.append(sum(differences)/len(seeds))
    rng=random.Random(320002026)
    n=len(day)
    error=sorted(sum(day[rng.randrange(n)] for _ in day)/n for _ in range(4000))
    return dict(difference=sum(day)/n,rounds=n,interval95=[error[100],error[3899]])


def read_audit():
    input=HERE/"audit.bin.gz"
    log=HERE/"audit-events.tsv"
    manifest=json.loads((HERE/"generation.json").read_bytes())
    audit=json.loads((HERE/"audit.json").read_bytes())
    assert digest(input)==audit["binary_sha256"] and digest(log)==audit["events_sha256"]
    assert manifest["frozen_sha256"]==audit["frozen_sha256"]
    assert manifest["official_sha256"]==audit["official_sha256"]
    assert digest(HERE/"Audit32000.java")==audit["audit_java_sha256"] and digest(HERE/"audit.py")==audit["audit_py_sha256"]
    assert digest(PRIOR/"results.json")==manifest["source_sha256"]["four-set-16000/results.json"]
    cases={}
    comparators={}
    record=Struct(">80I")
    with gzip.open(input,"rb") as f:
        assert Struct(">III").unpack(f.read(12))==(32003,5,8)
        for i in range(1,32004):
            parsed=metrics(record.unpack(f.read(record.size)))
            if i<=32000: cases[i]=parsed
            else: comparators[REF[i]]=parsed
        hits=f.read()
    assert len(hits)==564*32003

    prior=json.loads((PRIOR/"results.json").read_bytes())
    assert comparators["557번"]==prior["control"]["557번"]
    assert comparators["585번"]==prior["control"]["585번"]
    assert comparators["6918번"]==prior["cases"]["6918"]
    stage={v:[] for v in ("raw","short","final")}
    stats={}
    exact,bonus=[],[]
    with log.open() as f:
        for row in f:
            label,*parts=row.rstrip("\n").split("\t")
            values=list(map(int,parts))
            if label=="counts":
                stats=dict(zip(("records","raw_complete","short_complete","four_complete","five_complete"),values,strict=True))
            elif label=="stage":
                for key,value in zip(stage,values[1:],strict=True):
                    if value: stage[key].append(values[0])
            else:
                case,r,context,group,number,raw,short,issue,complete=values
                assert label in ("exact","bonus")
                (exact if label=="exact" else bonus).append(dict(case=case,round=r,context=context+1,group=group,
                     number=f"{number:06d}",raw_position=raw,short_position=short,issue_position=issue,complete=complete))
    assert stats["records"]==18_048_000
    return cases,comparators,hits,stage,stats,exact,bonus,manifest


def summarize():
    if any((HERE/p).exists() for p in ("results.json","comparison.html")):
        raise FileExistsError("이미 보존한 결과입니다.")
    cases,refs,hits,stage,stats,exact,bonus,manifest=read_audit()

    def score(i,n,block):
        return cases[i][str(n)][block]

    def improves(i,n,block):
        v=score(i,n,block); base=refs["585번"][str(n)][block]
        return v["regular"]>base["regular"] and v["any"]>base["any"]

    def rank(i,n,block):
        primary=score(i,n,block)
        return primary["regular"],primary["exact"],score(i,5,block)["regular"],primary["fifth"],-i

    qualified={}
    for block in BLOCKS:
        four=[i for i in ARMS if improves(i,4,block) and score(i,4,block)["exact"]]
        five=[i for i in ARMS if improves(i,5,block) and score(i,5,block)["exact"]]
        qualified[block]=dict(four=sorted(four,key=lambda i:rank(i,4,block),reverse=True),
                              five=sorted(five,key=lambda i:rank(i,5,block),reverse=True),
                              both=sorted((i for i in four if improves(i,5,block)),key=lambda i:rank(i,4,block),reverse=True))
    closest=(i for i in ARMS if score(i,4,"common")["exact"])
    best=dict(
        selected=next(iter(qualified["selection"]["four"]),None),
        four=next(iter(qualified["common"]["four"]),None),
        both=next(iter(qualified["common"]["both"]),None),
        five=next(iter(qualified["common"]["five"]),None),
        nearest=max(closest,key=lambda i:rank(i,4,"common"),default=None),
        highest4=max(ARMS,key=lambda i:rank(i,4,"common")),
        highest5=max(ARMS,key=lambda i:rank(i,5,"common")),
    )
    uncertainty={}
    for case in dict.fromkeys(best.values()):
        if case is None: continue
        uncertainty[case]={str(n):{period:paired(hits,case,32002,n,period) for period in SCOPES} for n in SIZES}
    counts={str(n):sum(improves(i,n,"common") for i in ARMS) for n in SIZES}
    result=dict(cases=cases,references=refs,best=best,qualified=qualified,frequency_above_585=counts,
                interval_vs_585=uncertainty,stage_rounds=stage,verified=stats,exact=exact,bonus=bonus,
                frozen_sha256=manifest["frozen_sha256"],summarizer_sha256=digest(Path(__file__)))
    with (HERE/"results.json").open("x") as f:
        json.dump(result,f,separators=(",",":"),ensure_ascii=False)
        f.write("\n")
    render(result)


def render(result):
    plan=json.loads((HERE/"plan.json").read_bytes())
    base="""<!doctype html><html lang="ko"><meta charset="utf-8"><title>첫 4세트 · 연금복권 32,000개 비교</title>
<style>
body{font:16px system-ui,sans-serif;background:#f5f8f6;color:#1c332a;margin:32px auto;padding:0 20px;max-width:1260px}
h2{margin-top:32px}p{line-height:1.6}table{border-collapse:collapse;width:100%;background:#fff}th,td{padding:8px;text-align:left;border-bottom:1px solid #d6e3dc}
th{background:#e4efe8}a{color:#146244}
</style><h1>첫 4세트 · 연금복권 32,000개 비교</h1>
<p>585번 12,000개 변형 · 6918번 12,000개 변형 · 별도 구조 8,000개. 같은 185회·세 시드로 첫 4세트와 5세트를 비교했습니다.</p>"""
    h=[base]
    def row(cols,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(c))}</{tag}>" for c in cols)+"</tr>"
    def table(cols):
        return "<table><thead>"+row(cols,"th")+"</thead><tbody>"
    close="</tbody></table>"
    h.extend(["<h2>기준과 주요 후보</h2>",table(["방식","구간","세트 수","7등 이상 평균","하나 이상","6등 이상","5등 이상","일반 여섯 자리"])])
    groups=result["references"].copy()
    labels={"selected":"앞 구간 선정","four":"첫 4세트 목표","both":"첫 4·5세트 빈도 개선","five":"첫 5세트 목표",
            "nearest":"여섯 자리 적중 중 4세트 최고","highest4":"첫 4세트 빈도 최고","highest5":"첫 5세트 빈도 최고"}
    displayed=set()
    for key,i in result["best"].items():
        if i is None or i in displayed: continue
        groups[f"{i}번 · {labels[key]}"]=result["cases"][i]
        displayed.add(i)
    for name,score in groups.items():
        for size,blocks in score.items():
            for block,label in (("common","157~341회"),("selection","앞 123회"),("late","뒤 62회"),("seed3","시드 3"),("new","342~344회")):
                v=blocks[block]
                h.append(row([name,label,size,f"{v['regular_mean']:.3f}",f"{v['any']}/{v['conditions']} ({v['any_rate']:.1%})",
                              v["sixth"],v["fifth"],v["exact"]]))
    h.extend([close,"<h2>여섯 자리가 최종 발급까지 남은 사례</h2>",
              table(["구분","케이스","회차","시드","번호","원본 순번","압축 순번","발급 순번"])])
    for key,label in (("exact","일반"),("bonus","보너스")):
        for e in result[key]:
            n=f"{e['group']}조 {e['number']}" if key=="exact" else e["number"]
            h.append(row([label,REF.get(e["case"],e["case"]),e["round"],e["context"],n,e["raw_position"],
                          e["short_position"],e["issue_position"]]))
    h.extend([close,"<h2>비교 우선순위 상위 방식</h2><p>32,000개 전체의 회차 구간별 지표는 <a href='results.json'>전체 채점 자료</a>에 있습니다.</p>",
              table(["케이스","계열","원본","압축","끝자리 분포","발급","4세트 평균","5세트 평균","4세트 여섯 자리","5세트 여섯 자리"])])
    selected=list(dict.fromkeys([*result["qualified"]["common"]["four"],*result["qualified"]["common"]["five"],
                                *[i for i in result["best"].values() if i is not None]]))[:300]
    for i in selected:
        x,y=[result["cases"][i][str(n)]["common"] for n in SIZES]
        h.append(row([i,*choice_specs(plan,i),f"{x['regular_mean']:.3f}",f"{y['regular_mean']:.3f}",x["exact"],y["exact"]]))
    h.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(h))


if __name__=="__main__":
    summarize()
