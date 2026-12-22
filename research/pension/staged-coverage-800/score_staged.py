"""Validate frozen candidate dictionaries and score the 800 cases."""
from collections import Counter
import gzip
from html import escape
import json
from math import comb
from pathlib import Path
from struct import Struct
import sys

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"first-five-400"
BASE=HERE.parent/"portfolio-followup-100"
sys.path.insert(0,str(PRIOR))
from score_first_five import audit_picks, distance, evaluate, make_contexts, scoring_keys, stage_value, union
from run import checked_draws,digest
from score import SEGMENTS, SIZES, STAGES, unpack_numbers

ARMS=range(1,801)
ROUNDS=range(157,342)
NONE=65535
HEADER=Struct(">HB")
COUNT=Struct(">H")
RAW=Struct(">iH")
PAIR=Struct(">HH")


def read_count(f):
    return COUNT.unpack(f.read(COUNT.size))[0]


def read_stages(f,past,ordinary,bonus):
    raw,short=[],[]
    cache={}
    for _ in range(read_count(f)):
        opposite,attempts=RAW.unpack(f.read(RAW.size))
        values=unpack_numbers(f)
        members=set(values)
        assert 0<=len(values)<=250 and len(values)<=attempts<=20000 and len(members)==len(values)
        assert all(0<=n<1_000_000 and n not in past for n in values)
        if opposite>=0:
            assert all(n%10!=opposite%10 and distance(n,opposite)>=3 for n in values)
        raw.append((opposite,values,members,(*stage_value(values,ordinary,bonus,cache),len(values)==250)))
    for _ in range(read_count(f)):
        raw_id=read_count(f)
        values=unpack_numbers(f)
        assert len(raw[raw_id][1])==250 and len(values)==50 and len(set(values))==50 and set(values)<=raw[raw_id][2]
        short.append((raw_id,values,(*stage_value(values,ordinary,bonus,cache),True)))
    return raw,short


def score_case(f,single,raw,short,cases,arm,seg,r,group,n,b,exact,bonuses):
    ids=[PAIR.unpack(f.read(PAIR.size)) for _ in range(1 if single else 2)]
    picks=unpack_numbers(f)
    assert len(picks)<=(1 if single else 10)
    validation_pools=[]
    raw_stages,short_stages=[],[]
    for i,(raw_id,short_id) in enumerate(ids):
        if raw_id==NONE:
            assert short_id==NONE and i==1 and not picks
            validation_pools.append((None,[],[]))
            raw_stages.append((0,False,False))
            short_stages.append((0,False,False))
            continue
        opposite,original,_,metrics=raw[raw_id]
        assert opposite==(-1 if i==0 else picks[0])
        raw_stages.append(metrics)
        if short_id==NONE:
            assert len(original)<250
            shortlist=[]
            short_stages.append((0,False,False))
        else:
            parent,shortlist,short_metrics=short[short_id]
            assert parent==raw_id
            short_stages.append(short_metrics)
        validation_pools.append((None,original,shortlist))
    audit_picks(validation_pools,picks)
    stages=[(max(v[0] for v in results),any(v[1] for v in results),all(v[2] for v in results))
            for results in (raw_stages,short_stages)]
    for limit in (1,) if single else SIZES:
        evaluate(cases[arm][seg+str(limit)],stages,picks,limit,r,n,b)
    for number,events in ((n,exact),(b,bonuses)):
        if number in picks:
            i=picks.index(number)
            _,original,shortlist=validation_pools[i%2]
            events.append(dict(case=arm,context=seg,round=r,number=f"{number:06d}",group=int(group),
                               raw_position=original.index(number)+1,short_position=shortlist.index(number)+1,
                               issue_position=i+1,first_five=not single and i<5,
                               completed5=not single and len(picks)>=5,completed10=not single and len(picks)>=10))


def paired(case,baseline):
    gain,loss=sorted(case-baseline),sorted(baseline-case)
    n=len(gain)+len(loss)
    p=min(1.,2*sum(comb(n,k) for k in range(min(len(gain),len(loss))+1))/2**n)
    return dict(gained=gain,lost=loss,difference_pp=100*(len(gain)-len(loss))/len(ROUNDS),
                p_exact=p,adjusted_p=min(1.,1600*p))


def run():
    frozen=HERE/"frozen.bin.gz"
    manifest=json.loads((HERE/"generation.json").read_bytes())
    assert all(digest(HERE.parent/name)==value for name,value in manifest["files_sha256"].items())
    official=BASE/"official-draws.json"
    assert digest(frozen)==manifest["frozen_sha256"] and digest(official)==manifest["official_sha256"]
    if any((HERE/p).exists() for p in ("results.json","comparison.html")):
        raise FileExistsError("기존 채점 결과를 덮어쓸 수 없습니다.")
    history=checked_draws(official)
    prior_result=json.loads((PRIOR/"results.json").read_bytes())
    assert prior_result["frozen_sha256"]==manifest["previous_frozen_sha256"]
    baseline=json.loads((BASE/"results.json").read_bytes())["results"]["0"]
    winners={int(history[r][1]) for r in range(1,157)}
    cases={i:make_contexts() for i in ARMS}
    exact,bonuses=[],[]
    pool_count=0
    shortlist_count=0
    records=0
    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            group,n,b=history[r]
            n,b=int(n),int(b)
            for context,name in enumerate(SEGMENTS):
                assert HEADER.unpack(f.read(HEADER.size))==(r,context)
                raw,short=read_stages(f,winners,n,b)
                pool_count+=len(raw)
                shortlist_count+=len(short)
                for arm in ARMS:
                    score_case(f,context>=3,raw,short,cases,arm,name,r,group,n,b,exact,bonuses)
                    records+=1
            winners.add(n)
            if (r-156)%50==0:
                print(f"채점 검증 회차 {r}",flush=True)
        assert f.read(1)==b""
    assert records==740000
    comparisons={}
    nominees={}
    panels={}
    for size in SIZES:
        def order(i):
            hits=[sum(r<=279 for r in cases[i][s+str(size)]["exact"]["final"]) for s in SEGMENTS[:2]]
            return min(hits),sum(hits),-i
        best=max(ARMS,key=order)
        nominees[size]=best if order(best)[0]>0 else None
        key="sequence"+str(size)
        comparisons[size]={i:paired(set(cases[i][key]["exact"]["final"]),set(baseline[key]["exact"]["final"])) for i in ARMS}
        panels[size]={"800개":union(cases.values(),size),**prior_result["stage_union"][str(size)]}
    result={"cases":cases,"stage_union":panels,"nominees":nominees,"comparisons_vs36_seed1":comparisons,
            "exact_events":exact,"bonus_events":bonuses,"verified_rows":records,"audited_raw_pools":pool_count,
            "audited_shortlists":shortlist_count,"frozen_sha256":manifest["frozen_sha256"],
            "scorer_sha256":digest(HERE/"score_staged.py")}
    with (HERE/"results.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    render(result)


def render(result):
    plan=json.loads((HERE/"plan.json").read_bytes())
    body=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 생성 800개 방식 결과</title>
<style>
body{background:#f6f8f7;font:16px system-ui,sans-serif;color:#16312a;margin:30px auto;padding:0 20px;max-width:1250px}
table{border-collapse:collapse;width:100%;background:white}td,th{text-align:left;padding:8px;border-bottom:1px solid #d7e4de}
th{background:#e4efe9}p{line-height:1.55}h2{margin-top:32px}a{color:#115b48}
</style>
<h1>연금복권 생성 800개 방식 결과</h1>
<p>157~341회 · 공통 고정 시드 3개 · 첫 5개 및 10개 · 출현형과 혼합형 단독 발급</p>
<p>1등은 여섯 자리와 당첨 조가 모두 일치해야 합니다. 일반 여섯 자리와 보너스 적중을 따로 표시합니다.</p>"""]
    def row(fields,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(f))}</{tag}>" for f in fields)+"</tr>"
    def table(fields):
        return "<table><thead>"+row(fields,"th")+"</thead><tbody>"
    close="</tbody></table>"
    body.extend(["<h2>원본 → 압축 → 발급에서 여섯 자리가 일치한 회차 수</h2>",
                 table(["실험","발급 수","원본 250","압축 50","최종","최종 적중 회차"])])
    for size,panels in result["stage_union"].items():
        for label,data in panels.items():
            body.append(row([label,size,*[len(data[s]) for s in STAGES],", ".join(map(str,data["final"])) or "없음"]))
    body.extend([close,"<h2>최종 발급 적중의 순서</h2>",
                 table(["구분","케이스","회차","시드·유형","번호","원본 순번","압축 순번","발급 순번"])])
    for key,label in (("exact_events","일반"),("bonus_events","보너스")):
        for hit in result[key]:
            n=f"{hit['group']}조 {hit['number']}" if label=="일반" else hit["number"]
            body.append(row([label,hit["case"],hit["round"],hit["context"],n,
                             hit["raw_position"],hit["short_position"],hit["issue_position"]]))
    body.extend([close,"<h2>전체 케이스</h2><p>세 시드의 원본 → 압축 → 첫 5개에서 일반 여섯 자리가 일치한 회차 수입니다. 다른 예산과 등수별 분포는 <a href='results.json'>채점 상세</a>에 있습니다.</p>",
                 table(["케이스","원본","압축","발급","시드 1","시드 2","시드 3"])])
    for arm,case in result["cases"].items():
        i=arm-1
        methods=[plan["raw"][i//80],plan["short"][i%80//8],plan["pick"][i%8]]
        hits=[" → ".join(str(len(case[k]["exact"][s])) for s in STAGES) for k in scoring_keys(5)]
        body.append(row([arm,*methods,*hits]))
    body.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(body))


if __name__=="__main__":
    run()
