"""Audit frozen candidates separately from draw scoring."""
from collections import Counter
import gzip
from html import escape
import json
from math import comb
import struct
import sys

from replay import HERE, PRIOR, BASE, checked_draws, digest

sys.path.insert(0,str(BASE))
from score import SEGMENTS, SIZES, STAGES, threshold, unpack_numbers

ARMS=range(1,401)
ROUNDS=range(157,342)
UNION_LABELS=("400개","직전 200개","이전 100개","앱 36번","이전 73번","이전 77번","직전 180번","자유 균등")


def make_contexts():
    return {seg+str(size):{
        "complete":0,"raw_complete":0,"short_complete":0,
        "exact":{s:[] for s in STAGES},"bonus":{s:[] for s in STAGES},
        "depth":{s:Counter() for s in STAGES}}
        for i,seg in enumerate(SEGMENTS) for size in ((1,) if i>=3 else SIZES)}


def distance(n,m):
    different=0
    for _ in range(6):
        n,a=divmod(n,10)
        m,b=divmod(m,10)
        different+=a!=b
    return different


def can_issue(n,picks,suffixes):
    if not picks:
        return True
    return n%100 not in suffixes and n not in picks and n%10!=picks[-1]%10 and distance(n,picks[-1])>=3


def audit_picks(pools,picks):
    assert len(set(picks))==len(picks)
    previous=[]
    last_uses=[0]*10
    for j,n in enumerate(picks):
        short=pools[j%2][2]
        suffixes={m%100 for m in previous[-3:]}
        assert n in short and can_issue(n,previous,suffixes)
        usage=last_uses[n%10]
        if usage:
            assert not any(last_uses[m%10]<usage and can_issue(m,previous,suffixes) for m in short)
        previous.append(n)
        last_uses[n%10]+=1


def stage_value(values,ordinary,bonus,cache):
    key=tuple(values)
    state=cache.get(key)
    if state is None:
        state=threshold(key,ordinary),bonus in key
        cache[key]=state
    return state


def evaluate(row,stage_results,valid_picks,size,r,ordinary,bonus):
    row["complete"]+=len(valid_picks)>=size
    row["raw_complete"]+=stage_results[0][2]
    row["short_complete"]+=stage_results[1][2]
    picks=valid_picks[:size] if len(valid_picks)>=size else []
    for stage,(d,bonus_hit,_) in zip(STAGES,(*stage_results,(threshold(picks,ordinary),bonus in picks,None))):
        row["depth"][stage][d]+=1
        if d==6:
            row["exact"][stage].append(r)
        if bonus_hit:
            row["bonus"][stage].append(r)


def prior_panels():
    previous=json.loads((PRIOR/"results.json").read_bytes())
    panels=previous["stage_union"]
    case180=previous["cases"]["180"]
    converted={key:{"exact":value["hits"]} for key,value in case180.items()}
    for size in SIZES:
        panels[str(size)]["180"]=union([converted],size)
    return panels


def scoring_keys(size):
    return [seg+str(size) for seg in SEGMENTS[:3]]


def union(arms,size):
    arms=list(arms)
    return {stage:sorted({r for case in arms for key in scoring_keys(size) for r in case[key]["exact"][stage]})
            for stage in STAGES}


def paired(alt,ref):
    gain,loss=sorted(alt-ref),sorted(ref-alt)
    discordant=len(gain)+len(loss)
    p=min(1.,2*sum(comb(discordant,i) for i in range(min(len(gain),len(loss))+1))/2**discordant)
    return {"gained":gain,"lost":loss,"difference_pp":100*(len(gain)-len(loss))/len(ROUNDS),
            "p_exact":p,"adjusted_p":min(1.,800*p)}


def score():
    frozen=HERE/"frozen.bin.gz"
    manifest=json.loads((HERE/"generation.json").read_bytes())
    if any(digest(HERE.parent/name)!=value for name,value in manifest["source_sha256"].items()):
        raise ValueError("고정 당시 소스와 대조 자료의 해시 오류")
    if digest(frozen)!=manifest["frozen_sha256"] or digest(BASE/"official-draws.json")!=manifest["official_sha256"]:
        raise ValueError("고정 후보 또는 당첨표 해시 오류")
    if any((HERE/name).exists() for name in ("results.json","comparison.html")):
        raise FileExistsError("채점 결과를 덮어쓸 수 없습니다.")
    history=checked_draws(BASE/"official-draws.json")
    passed={int(history[r][1]) for r in range(1,157)}
    cases={i:make_contexts() for i in ARMS}
    exact_events, bonus_events=[],[]
    records=0

    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            group,n,b=history[r]
            ordinary,bonus=int(n),int(b)
            for context,seg in enumerate(SEGMENTS):
                single=context>=3
                raw_cache=set()
                stage_cache={}
                for arm in ARMS:
                    key=struct.unpack(">HBH",f.read(5))
                    if key!=(r,context,arm):
                        raise ValueError(f"회차·시드·케이스 순서 오류 {key}")
                    pools=[(struct.unpack(">H",f.read(2))[0],unpack_numbers(f),unpack_numbers(f))
                           for _ in range(1 if single else 2)]
                    picks=unpack_numbers(f)
                    assert len(picks)<=(1 if single else 10)
                    raw_state,short_state=[],[]
                    for typ,(attempts,raw,short) in enumerate(pools):
                        opposite=-1 if typ==0 or not picks else picks[0]
                        assert 20000>=attempts>=len(raw) and len(raw)<=250 and len(short)==(50 if len(raw)==250 else 0)
                        assert not (typ==1 and raw and opposite<0)
                        raw_key=(opposite,tuple(raw))
                        ordered_set=set(raw)
                        if raw_key not in raw_cache:
                            assert len(ordered_set)==len(raw)
                            assert all(0<=n<1_000_000 and n not in passed for n in raw)
                            if opposite>=0:
                                assert all(m%10!=opposite%10 and distance(m,opposite)>=3 for m in raw)
                            raw_cache.add(raw_key)
                        assert len(set(short))==len(short) and set(short)<=ordered_set
                        raw_state.append((*stage_value(raw,ordinary,bonus,stage_cache),len(raw)==250))
                        short_state.append((*stage_value(short,ordinary,bonus,stage_cache),len(short)==50))
                    audit_picks(pools,picks)
                    stage_results=[(max(v[0] for v in part),any(v[1] for v in part),all(v[2] for v in part))
                                   for part in (raw_state,short_state)]
                    for size in (1,) if single else SIZES:
                        evaluate(cases[arm][seg+str(size)],stage_results,picks,size,r,ordinary,bonus)
                    for target,events in ((ordinary,exact_events),(bonus,bonus_events)):
                        if target in picks:
                            index=picks.index(target)
                            _,raw,short=pools[index%2]
                            events.append({"case":arm,"context":seg,"round":r,"group":int(group),"number":f"{target:06d}",
                                           "raw_position":raw.index(target)+1,"short_position":short.index(target)+1,
                                           "issue_position":index+1,"first_five":not single and index<5,
                                           "budget_complete":len(picks)>=(1 if single else 10)})
                    records+=1
            passed.add(ordinary)
        assert f.read(1)==b""
    assert records==370000

    previous=prior_panels()
    comparison={}
    nominees={}
    old=json.loads((BASE/"results.json").read_bytes())["results"]["0"]
    panel={}
    for size in SIZES:
        def order(arm):
            early=[sum(r<=279 for r in cases[arm][s+str(size)]["exact"]["final"]) for s in SEGMENTS[:2]]
            return min(early),sum(early),-arm
        best=max(ARMS,key=order)
        nominees[size]=best if order(best)[0]>=1 else None
        key="sequence"+str(size)
        comparison[size]={i:paired(set(cases[i][key]["exact"]["final"]),set(old[key]["exact"]["final"])) for i in ARMS}
        reference=previous[str(size)]
        panel[size]=dict(zip(UNION_LABELS,[union(cases.values(),size),reference["new"],reference["previous100"],
                                          reference["36"],reference["73"],reference["77"],reference["180"],reference["uniform"]]))

    out={"cases":cases,"stage_union":panel,"verified_rows":records,"exact_events":exact_events,"bonus_events":bonus_events,
         "nominees":nominees,"comparisons_vs36_seed1":comparison,
         "frozen_sha256":manifest["frozen_sha256"],"scorer_sha256":digest(HERE/"score_first_five.py")}
    with (HERE/"results.json").open("x") as f:
        json.dump(out,f,separators=(",",":"),ensure_ascii=False)
        f.write("\n")
    render(out)


def render(out):
    plan=json.loads((HERE/"plan.json").read_bytes())
    h=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 첫 5개 발급 · 400개 실험</title>
<style>
body{background:#f6f8f7;color:#182e29;font:16px system-ui,sans-serif;margin:0 auto;max-width:1180px;padding:32px 20px}
h1{font-size:30px}h2{margin-top:36px}p{line-height:1.6}table{border-collapse:collapse;width:100%;background:#fff;margin:12px 0 24px}th,td{text-align:left;padding:8px;border-bottom:1px solid #d5e0dc}th{background:#e6efeb}td:first-child{white-space:nowrap}a{color:#155e4d}
</style>
<h1>연금복권 첫 5개 발급 실험</h1>
<p>새 400개 방식 · 157~341회 · 동일 시드 3개 · 단독 발급과 순차 첫 5개·10개</p>
<p>서로 다른 실제 추첨 회차를 셉니다. 일반 1등은 표의 여섯 자리와 당첨 조가 모두 필요합니다.</p>"""]
    def row(cells,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(c))}</{tag}>" for c in cells)+"</tr>"
    def table(columns):
        return "<table><thead>"+row(columns,"th")+"</thead><tbody>"
    close="</tbody></table>"
    h.extend(["<h2>원본 → 압축 → 발급의 일반 여섯 자리 적중</h2>",table(["비교","발급 수","원본","압축","최종","최종 적중 회차"])])
    for size,panels in out["stage_union"].items():
        for title,result in panels.items():
            h.append(row([title,size,*[len(result[s]) for s in STAGES],", ".join(map(str,result["final"])) or "없음"]))
    h.append(close)
    h.extend(["<h2>최종 발급에서 여섯 자리가 일치한 번호</h2>",table(["구분","케이스","회차","시드·유형","번호","원본 순번","압축 순번","발급 순번"])])
    for key,label in (("exact_events","일반"),("bonus_events","보너스")):
        for e in out[key]:
            number=f"{e['group']}조 {e['number']}" if label=="일반" else e["number"]
            h.append(row([label,e["case"],e["round"],e["context"],number,
                          e["raw_position"],e["short_position"],e["issue_position"]]))
    h.extend([close,"<h2>400개 전체 케이스</h2><p>시드별 칸은 원본 → 압축 → 발급의 적중 회차 수입니다. 단독·10개 발급과 일반 등수별 집계는 <a href='results.json'>전체 채점 결과</a>에 있습니다.</p>",
              table(["케이스","원본","압축","발급","시드 1 · 첫 5개","시드 2 · 첫 5개","시드 3 · 첫 5개"])])
    for i,contexts in out["cases"].items():
        definition=[plan["raw"][(i-1)//40],plan["short"][(i-1)%40//5],plan["pick"][(i-1)%5]]
        stages=[" → ".join(str(len(contexts[k]["exact"][s])) for s in STAGES) for k in scoring_keys(5)]
        h.append(row([i,*definition,*stages]))
    h.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(h))


if __name__=="__main__":
    score()
