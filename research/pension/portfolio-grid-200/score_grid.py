"""Audit each frozen list, then compare coverage and final ranks with prior experiments."""
from collections import Counter, defaultdict
import gzip
from html import escape
import json
from math import comb
import struct
import sys

from replay import HERE, PRIOR, checked_draws, digest

sys.path.insert(0, str(PRIOR))
from score import SEGMENTS, STAGES, SIZES, threshold, unpack_numbers, verify

REFERENCES = {"36": "0", "73": "73", "77": "77"}
ARMS = range(1, 201)
WINDOW = 185


def empty():
    return {"complete": 0, "raw_complete": 0, "short_complete": 0,
            "hits":{s:[] for s in STAGES}, "bonus":{s:[] for s in STAGES},
            "depth":{s:Counter() for s in STAGES}}


def paired(candidate, reference):
    gained, lost = sorted(candidate-reference), sorted(reference-candidate)
    n=len(gained)+len(lost)
    p=min(1.,2*sum(comb(n,k) for k in range(min(len(gained),len(lost))+1))/2**n)
    return {"new_rounds":gained,"missed_rounds":lost,"difference_pp":100*(len(gained)-len(lost))/WINDOW,
            "p_exact":p,"p_bonferroni_400":min(1.,400*p)}


def budget_keys(size):
    return [s+str(size) for s in SEGMENTS[:3]]


def reach(data, size, field="hits"):
    data=list(data)
    return {stage:sorted({r for case in data for k in budget_keys(size) for r in case[k][field][stage]})
            for stage in STAGES}


def prior_reference():
    before=json.loads((PRIOR/"results.json").read_bytes())["results"]
    baseline=json.loads((HERE.parent/"filter-relaxation-100/results.json").read_bytes())
    result={}
    for name,source in REFERENCES.items():
        result[name]={key:{"hits":row["exact"],"bonus":row["bonus"],"complete":row["completed"]}
                      for key,row in before[source].items()}
    result["uniform"]={k:{"hits":baseline["methods"]["-999"][k]["rounds6"],
                          "bonus":baseline["methods"]["-999"][k]["rounds_bonus"]}
                       for size in SIZES for k in budget_keys(size)}
    return before, result


def run():
    frozen=HERE/"frozen.bin.gz"
    manifest=json.loads((HERE/"generation.json").read_bytes())
    for path,key in ((frozen,"frozen_sha256"),(PRIOR/"results.json","prior_results_sha256"),
                     (PRIOR/"official-draws.json","official_sha256"),(PRIOR/"frozen.bin.gz","previous_frozen_sha256")):
        if digest(path)!=manifest[key]:
            raise ValueError(f"파일 무결성 오류 {path.name}")
    if any(digest(HERE/name)!=h for name,h in manifest["source_sha256"].items()):
        raise ValueError("실행 소스 무결성 오류")
    if (HERE/"results.json").exists() or (HERE/"comparison.html").exists():
        raise FileExistsError("기존 채점 결과가 있습니다.")
    history=checked_draws(PRIOR/"official-draws.json")
    before, references=prior_reference()
    prefix={int(history[r][1]) for r in range(1,157)}
    measurements=defaultdict(empty)
    score_events, bonus_events = [], []
    failed=Counter()
    with gzip.open(frozen,"rb") as stream:
        for r in range(157,342):
            group,n,b=history[r]
            ordinary,bonus=int(n),int(b)
            for context,name in enumerate(SEGMENTS):
                solo=context>=3
                for arm in ARMS:
                    row=struct.unpack(">HBB",stream.read(4))
                    if row!=(r,context,arm):
                        raise ValueError(f"누락·중복 행 {row} (예상 {(r,context,arm)})")
                    pools=[]
                    for _ in range(1 if solo else 2):
                        attempts,=struct.unpack(">H",stream.read(2))
                        pools.append((attempts,unpack_numbers(stream),unpack_numbers(stream)))
                    picks=unpack_numbers(stream)
                    verify(pools,picks,prefix)
                    raw=[n for _,values,_ in pools for n in values]
                    short=[n for _,_,values in pools for n in values]
                    raw_depth,short_depth=threshold(raw,ordinary),threshold(short,ordinary)
                    assert 0 <= len(picks) <= (1 if solo else 10)
                    raw_ok=all(len(values)==250 for _,values,_ in pools)
                    short_ok=all(len(values)==50 for _,_,values in pools)
                    failed[name+" 원본"] += not raw_ok
                    failed[name+" 압축"] += not short_ok
                    for size in (1,) if solo else SIZES:
                        data=measurements[(arm,name+str(size))]
                        completed=len(picks)>=size
                        data["complete"]+=completed
                        data["raw_complete"]+=raw_ok
                        data["short_complete"]+=short_ok
                        valid=picks[:size] if completed else []
                        depth=threshold(valid,ordinary)
                        for stage,d,values in zip(STAGES,(raw_depth,short_depth,depth),(raw,short,valid)):
                            data["depth"][stage][d]+=1
                            if d==6:
                                data["hits"][stage].append(r)
                            if bonus in values:
                                data["bonus"][stage].append(r)
                        if size==1 or size==10:
                            for target,events in ((ordinary,score_events),(bonus,bonus_events)):
                                if target not in valid:
                                    continue
                                slot=valid.index(target)
                                _,raw_pool,short_pool=pools[slot%2]
                                events.append(dict(case=arm,context=name,round=r,group=int(group),number=f"{target:06d}",
                                                   raw_position=raw_pool.index(target)+1,short_position=short_pool.index(target)+1,
                                                   issue_position=slot+1))
            prefix.add(ordinary)
        assert stream.read(1)==b""
    cases={str(i):{s+str(k):measurements[(i,s+str(k))] for s in SEGMENTS for k in ((1,) if s in SEGMENTS[3:] else SIZES)}
           for i in ARMS}
    assert len(measurements)==1600
    panel = {}
    for k in SIZES:
        panel[str(k)] = {
            "new":reach(cases.values(),k),
            "previous100":reach(({key:{"hits":v["exact"]} for key,v in d.items()} for case,d in before.items() if case!="0"),k),
            **{name:reach([data],k) for name,data in references.items()}
        }
    nominees={}
    comparison={}
    for k in SIZES:
        def order(arm):
            counts=[sum(r<=279 for r in cases[str(arm)][s+str(k)]["hits"]["final"]) for s in SEGMENTS[:2]]
            return min(counts),sum(counts),-arm
        ranked=max(ARMS,key=order)
        nominees[str(k)]=ranked if order(ranked)[0]>0 else None
        key="sequence"+str(k)
        comparison[str(k)]={str(arm):paired(set(cases[str(arm)][key]["hits"]["final"]),
                                            set(references["36"][key]["hits"]["final"])) for arm in ARMS}

    report={"rounds":WINDOW,"cases":cases,"stage_union":panel,"reference_cases":references,"nominees":nominees,
            "vs_36_seed1":comparison,"exact_events":score_events,"bonus_events":bonus_events,
            "verified_rows":WINDOW*200*5,"failure_counts":failed,"scorer_sha256":digest(HERE/"score_grid.py"),
            "frozen_sha256":manifest["frozen_sha256"]}
    with (HERE/"results.json").open("x") as file:
        json.dump(report,file,separators=(",",":"),ensure_ascii=False)
        file.write("\n")
    render(report)


def render(report):
    plan=json.loads((HERE/"plan.json").read_bytes())
    html=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 200개 방식 실험</title>
<style>body{font:16px system-ui,sans-serif;color:#15302b;background:#f5f8f7;max-width:1120px;margin:32px auto;padding:0 18px}h2{margin-top:34px}table{border-collapse:collapse;width:100%;background:#fff}th,td{padding:8px;text-align:left;border-bottom:1px solid #d5e1de}th{background:#e5eeeb}td:first-child{white-space:nowrap}p{line-height:1.55}</style>
<h1>연금복권 200개 방식 실험</h1>
<p>157~341회 · 세 시드 · 순차 5·10개와 유형별 단독 1개. 일반 여섯 자리 기준으로 250개 → 50개 → 최종 발급에서 해당 번호가 남았는지 확인했습니다.</p>"""]
    def table(headers):
        return "<table><thead><tr>"+"".join(f"<th>{escape(x)}</th>" for x in headers)+"</tr></thead><tbody>"
    def row(*fields):
        return "<tr>"+"".join(f"<td>{escape(str(x))}</td>" for x in fields)+"</tr>"
    close="</tbody></table>"
    html.extend(["<h2>여섯 자리가 일치한 서로 다른 회차 수</h2>",table(["패널","발급수","원본","압축","최종","최종 회차"])])
    for size in SIZES:
        for name,label in (("new","새 200개"),("previous100","직전 100개"),("36","앱 36번"),("73","직전 73번"),("77","직전 77번"),("uniform","자유 균등")):
            data=report["stage_union"][str(size)][name]
            html.append(row(label,size,*(len(data[s]) for s in STAGES),", ".join(map(str,data["final"])) or "없음"))
    html.extend([close,"<h2>최종까지 남은 번호</h2>",table(["구분","케이스","회차","조건","번호","원본 순번","압축 순번","발급 순번"])])
    for field,label in (("exact_events","일반 여섯 자리"),("bonus_events","보너스")):
        for e in report[field]:
            number=(str(e["group"])+"조 " if label.startswith("일반") else "")+e["number"]
            html.append(row(label,e["case"],e["round"],e["context"],number,e["raw_position"],e["short_position"],e["issue_position"]))
    html.extend([close,"<h2>전체 케이스</h2><p>각 칸은 원본 → 압축 → 최종 적중 회차 수입니다. 두 예산의 전체 지표는 <a href='results.json'>채점 결과</a>에 있습니다.</p>",
                 table(["케이스","원본 생성","압축·최종 선택","시드 1 · 10개","시드 2 · 10개","시드 3 · 10개","출현형 단독","혼합형 단독"])])
    for i in ARMS:
        results=report["cases"][str(i)]
        keys=budget_keys(10)+["appeared1","cold1"]
        html.append(row(i,plan["raw"][(i-1)//10],plan["downstream"][(i-1)%10],
                        *[" → ".join(str(len(results[k]["hits"][s])) for s in STAGES) for k in keys]))
    html.append(close)
    with (HERE/"comparison.html").open("x") as file:
        file.write("\n".join(html))


if __name__=="__main__":
    run()
