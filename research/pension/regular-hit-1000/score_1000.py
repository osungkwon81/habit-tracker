"""Audit the new 1,000-case comparison and score equal-size sets independently."""
import gzip
from html import escape
import json
from pathlib import Path
import random
import sys

from replay import official,digest,HERE,PRIOR
sys.path.insert(0,str(PRIOR))
from score_regular import Metrics as PreviousMetrics, app_controls, summary, SEGMENTS, SIZES, STAGES
from score_staged import HEADER, PAIR, NONE, audit_picks, read_stages, unpack_numbers

ROUNDS=range(157,345)
ARMS=range(1,1001)
BASELINES={1001:"기존 511번",1002:"기존 557번"}
SECTIONS={
    "common":(SEGMENTS[:3],slice(0,185)),
    "selection":(SEGMENTS[:2],slice(0,123)),
    "late":(SEGMENTS[:2],slice(123,185)),
    "seed3":((SEGMENTS[2],),slice(0,185)),
    "new":(SEGMENTS[:3],slice(185,188)),
}


class Metrics(PreviousMetrics):
    def __init__(self):
        super().__init__()
        for record in vars(self).values():
            record.extend(bytes(3))


def book():
    return {name+str(size):Metrics() for i,name in enumerate(SEGMENTS)
            for size in ((1,) if i>=3 else SIZES)}


def present(book):
    result={str(size):{name:summary(book,size,*section) for name,section in SECTIONS.items()
                       if name!="new" or len(book["sequence5"].regular)==188} for size in SIZES}
    result["1"]={name:summary(book,1,SEGMENTS[3:],section[1]) for name,section in SECTIONS.items()
                 if name in ("common","new") and (name!="new" or len(book["appeared1"].regular)==188)}
    return result


def compare(case,reference,period):
    seeds,span=SECTIONS[period]
    def averages(book):
        return [sum(v)/len(v) for v in zip(*(book[s+"5"].regular[span] for s in seeds))]
    values=[a-b for a,b in zip(averages(case),averages(reference),strict=True)]
    rng=random.Random(20261203)
    count=len(values)
    resamples=sorted(sum(values[rng.randrange(count)] for _ in values)/count for _ in range(4000))
    return dict(delta=sum(values)/count,rounds=count,interval95=[resamples[100],resamples[3899]])


def score():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    if any(digest(HERE.parent/name)!=value for name,value in manifest["source_sha256"].items()):
        raise ValueError("기록된 생성 원본 파일과 다릅니다.")
    frozen=HERE/"frozen.bin.gz"
    assert digest(frozen)==manifest["frozen_sha256"]
    assert digest(HERE/"official-draws.json")==manifest["official_sha256"]
    assert digest(PRIOR/"results.json")==manifest["previous_results_sha256"]
    if any((HERE/x).exists() for x in ("results.json","comparison.html")):
        raise FileExistsError("채점 파일이 이미 있습니다.")
    history=official()
    controls=app_controls(history,{"app_and_uniform_sha256":manifest["compared_app_sha256"]})
    cases={i:book() for i in range(1,1003)}
    exact,bonus=[],[]
    raw_stages={stage:set() for stage in STAGES}
    counts=dict(raw_complete=0,short_complete=0,records=0)
    previous={int(history[r][1]) for r in range(1,157)}
    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            group,n,b=history[r]
            n,b=int(n),int(b)
            for i,name in enumerate(SEGMENTS):
                single=i>=3
                assert HEADER.unpack(f.read(HEADER.size))==(r,i)
                raw,short=read_stages(f,previous,n,b)
                for case in cases:
                    ids=[PAIR.unpack(f.read(PAIR.size)) for _ in range(1 if single else 2)]
                    picks=unpack_numbers(f)
                    assert len(picks)<=(1 if single else 10)
                    pools=[]
                    for t,(raw_id,short_id) in enumerate(ids):
                        if raw_id==NONE:
                            assert t==1 and not picks and short_id==NONE
                            pools.append((None,[],[]))
                            continue
                        opposite,orig,_,stage=raw[raw_id]
                        assert opposite==(-1 if t==0 else picks[0])
                        if not single and case<=1000 and stage[0]==6:
                            raw_stages["raw"].add(r)
                        if short_id==NONE:
                            assert len(orig)<250
                            pools.append((None,orig,[]))
                            continue
                        parent,shortlist,stage=short[short_id]
                        assert parent==raw_id
                        if not single and case<=1000 and stage[0]==6:
                            raw_stages["short"].add(r)
                        pools.append((None,orig,shortlist))
                    audit_picks(pools,picks)
                    if case<=1000:
                        counts["records"]+=1
                        counts["raw_complete"]+=all(len(m)==250 for _,m,_ in pools)
                        counts["short_complete"]+=all(len(s)==50 for _,_,s in pools)
                    for size in (1,) if single else SIZES:
                        cases[case][name+str(size)].add(r-157,picks[:size],n,b,size)
                    for target,events in ((n,exact),(b,bonus)):
                        if target in picks:
                            pos=picks.index(target)
                            _,orig,shortlist=pools[pos%2]
                            events.append(dict(case=case,round=r,group=int(group),number=f"{target:06d}",
                                               context=name,raw_position=orig.index(target)+1,
                                               short_position=shortlist.index(target)+1,issue_position=pos+1,
                                               budget_complete=len(picks)))
                    if not single and case<=1000 and n in picks:
                        raw_stages["final"].add(r)
            previous.add(n)
            if (r-156)%47==0:
                print(f"채점 완료 {r}회",flush=True)
        assert f.read(1)==b""
    assert counts["records"]==940000
    prior=json.loads((PRIOR/"results.json").read_bytes())
    report={k:present(v) for k,v in cases.items()}
    for arm,old in ((1001,"511"),(1002,"557")):
        for size in (1,5,10):
            assert report[arm][str(size)]["common"]==prior["cases"][old][str(size)]["all"],(arm,size)
    def rank(arm,block):
        p=report[arm]["5"][block]
        return p["regular"],p["fifth"],p["exact"],-arm
    selected=max(ARMS,key=lambda arm:rank(arm,"selection"))
    retrospect=max(ARMS,key=lambda arm:rank(arm,"common"))
    balanced=[arm for arm in ARMS if report[arm]["5"]["common"]["exact"]]
    combined=max(balanced,key=lambda arm:rank(arm,"common")) if balanced else None
    references={"앱 36번":present(controls[36]),"자유 균등":present(controls[-999]),
                **{name:report[i] for i,name in BASELINES.items()}}
    result=dict(cases={i:report[i] for i in ARMS},control=references,selected=selected,full_best=retrospect,
                balanced=combined,candidate_pairs={f"{arm} 대 {label}":{block:compare(cases[arm],baseline,block)
                                   for block in ("late","seed3","common")}
                                   for arm in dict.fromkeys([selected,retrospect,combined]) if arm is not None
                                   for label,baseline in (("앱 36번",controls[36]),("기존 557번",cases[1002]))},
                exact=exact,bonus=bonus,stage_rounds={s:sorted(vals) for s,vals in raw_stages.items()},
                verified=counts,frozen_sha256=manifest["frozen_sha256"],scorer_sha256=digest(Path(__file__)))
    with (HERE/"results.json").open("x") as f:
        json.dump(result,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    render(result)


def render(result):
    plan=json.loads((HERE/"plan.json").read_bytes())
    h=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 7등 이상 1,000개 비교</title>
<style>
body{font:16px system-ui,sans-serif;color:#1e352c;background:#f5f8f6;max-width:1230px;margin:35px auto;padding:0 16px}
table{border-collapse:collapse;background:#fff;width:100%;margin:14px 0 24px}th,td{text-align:left;padding:8px;border-bottom:1px solid #d7e3dc}th{background:#e5efe9}h2{margin-top:34px}p{line-height:1.55}a{color:#14593f}
</style><h1>연금복권 7등 이상 1,000개 비교</h1>
<p>공통 157~341회와 세 시드 · 추가 342~344회를 별도로 집계 · 주 지표는 첫 5개에 포함된 일반 7등 이상 번호 수</p>"""]
    close="</tbody></table>"
    def row(cols,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(c))}</{tag}>" for c in cols)+"</tr>"
    def table(cols):
        return "<table><thead>"+row(cols,"th")+"</thead><tbody>"
    h.extend(["<h2>첫 5개 비교</h2>",table(["방법","구간","평균","7등 이상","6등 이상","5등 이상","1등 여섯 자리","한 개 이상 비율"])])
    groups=result["control"].copy()
    for flag,label in (("selected","앞 구간 선정"),("full_best","전체 평균 최고"),("balanced","여섯 자리와 7등 이상")):
        if (i:=result[flag]) is not None:
            groups[f"새 {i}번 · {label}"]=result["cases"][i]
    for name,groups_value in groups.items():
        for block,label in (("common","157~341회"),("late","280~341회 · 시드 1·2"),
                            ("seed3","157~341회 · 시드 3"),("new","342~344회")):
            if block not in groups_value["5"]: continue
            r=groups_value["5"][block]
            h.append(row([name,label,f"{r['regular_mean']:.3f}",f"{r['regular']}/{r['conditions']}",
                          r["sixth"],r["fifth"],r["exact"],f"{r['any_rate']:.1%}"]))
    h.extend([close,"<h2>최종 여섯 자리 또는 보너스</h2>",table(["구분","케이스","회차","시드·유형","번호","250개 순번","50개 순번","발급 순번"])])
    for field,label in (("exact","일반"),("bonus","보너스")):
        for r in result[field]:
            number=f"{r['group']}조 {r['number']}" if field=="exact" else r["number"]
            h.append(row([label,BASELINES.get(r["case"],r["case"]),r["round"],r["context"],number,
                          r["raw_position"],r["short_position"],r["issue_position"]]))
    h.extend([close,"<h2>1,000개 전체</h2><p>구간·등수별 세부 값은 <a href='results.json'>채점 상세</a>에서 확인할 수 있습니다.</p>",
              table(["케이스","250개","50개","발급","첫 5개 7등 이상 평균","여섯 자리","추가 3회 평균"])])
    for i,c in result["cases"].items():
        n=i-1
        common,new=c["5"]["common"],c["5"]["new"]
        h.append(row([i,plan["raw"][n//100],plan["short"][n%100//10],plan["pick"][n%10],
                      f"{common['regular_mean']:.3f}",common["exact"],f"{new['regular_mean']:.3f}"]))
    h.append(close)
    (HERE/"comparison.html").write_text("\n".join(h))


if __name__=="__main__":
    score()
