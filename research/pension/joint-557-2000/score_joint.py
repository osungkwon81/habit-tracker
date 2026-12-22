"""Check issued candidates and compare both targets against the same 557 replay."""
from collections import Counter
import gzip
from html import escape
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"regular-hit-1000"
sys.path.insert(0,str(PRIOR))
from score_1000 import (
    app_controls, audit_picks, book, compare, digest, official, present, read_stages, unpack_numbers,
    HEADER, NONE, PAIR, ROUNDS, SEGMENTS, SIZES, STAGES,
)

ARMS=range(1,2001)
CONTROL=2001


def score():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    assert manifest["arms"]==2001
    assert all(digest(HERE.parent/name)==value for name,value in manifest["source_sha256"].items())
    frozen=HERE/"frozen.bin.gz"
    assert digest(frozen)==manifest["frozen_sha256"]
    assert digest(PRIOR/"official-draws.json")==manifest["official_sha256"]
    if any((HERE/f).exists() for f in ("results.json","comparison.html")):
        raise FileExistsError("이미 채점한 결과가 있습니다.")
    history=official()
    books={i:book() for i in range(1,CONTROL+1)}
    past={int(history[r][1]) for r in range(1,157)}
    events,bonuses=[],[]
    coverage={s:set() for s in STAGES}
    count=Counter()
    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            group,n,b=history[r]
            n,b=int(n),int(b)
            for context,name in enumerate(SEGMENTS):
                single=context>=3
                assert HEADER.unpack(f.read(HEADER.size))==(r,context)
                raw,short=read_stages(f,past,n,b)
                valid=set()
                for arm in books:
                    links=[PAIR.unpack(f.read(PAIR.size)) for _ in range(1 if single else 2)]
                    picks=unpack_numbers(f)
                    assert len(picks)<=(1 if single else 10)
                    pools=[]
                    for t,(raw_id,short_id) in enumerate(links):
                        if raw_id==NONE:
                            assert t==1 and not picks and short_id==NONE
                            pools.append((None,[],[]))
                            continue
                        opposite,original,_,raw_stage=raw[raw_id]
                        assert opposite==(-1 if t==0 else picks[0])
                        if arm!=CONTROL and not single and raw_stage[0]==6:
                            coverage["raw"].add(r)
                        if short_id==NONE:
                            assert len(original)<250
                            pools.append((None,original,[]))
                            continue
                        parent,shortlist,short_stage=short[short_id]
                        assert parent==raw_id
                        if arm!=CONTROL and not single and short_stage[0]==6:
                            coverage["short"].add(r)
                        pools.append((None,original,shortlist))
                    validation_key=(*[pair[1] for pair in links],tuple(picks))
                    if validation_key not in valid:
                        audit_picks(pools,picks)
                        valid.add(validation_key)
                    if arm!=CONTROL:
                        count["completed_raw"]+=all(len(q)==250 for _,q,_ in pools)
                        count["completed_short"]+=all(len(q)==50 for _,_,q in pools)
                        count["cases"]+=1
                    for size in (1,) if single else SIZES:
                        books[arm][name+str(size)].add(r-157,picks[:size],n,b,size)
                    for v,output in ((n,events),(b,bonuses)):
                        if v not in picks:
                            continue
                        slot=picks.index(v)
                        _,orig,compressed=pools[slot%2]
                        output.append(dict(case=arm,round=r,group=int(group),number=f"{v:06d}",
                                           context=name,raw_position=orig.index(v)+1,short_position=compressed.index(v)+1,
                                           issue_position=slot+1,completed=len(picks)))
                    if arm!=CONTROL and not single and n in picks:
                        coverage["final"].add(r)
            past.add(n)
            if (r-156)%47==0:
                print(f"구조·발급·당첨 채점 {r}회 완료",flush=True)
        assert f.read(1)==b""
    assert count["cases"]==1880000
    previous=json.loads((PRIOR/"results.json").read_bytes())
    references=previous["control"]
    ref=present(books[CONTROL])
    assert ref==references["기존 557번"]
    table={i:present(books[i]) for i in ARMS}
    def ranked(i,block):
        r=table[i]["5"][block]
        return r["regular"],r["fifth"],r["exact"],-i

    qualified={}
    best={}
    for block in ("common","selection","late","seed3","new"):
        ref_row=ref["5"][block]
        qualifying=[i for i in ARMS if table[i]["5"][block]["regular"]>ref_row["regular"]
                    and table[i]["5"][block]["exact"]>=1]
        qualifying.sort(key=lambda i:ranked(i,block),reverse=True)
        qualified[block]=qualifying
        best[block]=max(ARMS,key=lambda i:ranked(i,block))

    candidates={label:qualified[scope][0] if qualified[scope] else None
                for label,scope in (("training_joint","selection"),("all_joint","common"))}
    candidates["frequency"]=best["common"]
    delta={i:{block:compare(books[i],books[CONTROL],block) for block in ("common","late","seed3")}
           for i in dict.fromkeys(candidates.values()) if i is not None}
    result=dict(cases=table,reference_557=ref,reference_511=references["기존 511번"],best_7plus=best,
                candidates=candidates,qualified=qualified,deltas_vs_557=delta,exact=events,bonus=bonuses,
                exact_stage_rounds={k:sorted(v) for k,v in coverage.items()},
                verified=count,frozen_sha256=manifest["frozen_sha256"],scorer_sha256=digest(HERE/"score_joint.py"))
    with (HERE/"results.json").open("x") as f:
        json.dump(result,f,separators=(",",":"),ensure_ascii=False)
        f.write("\n")
    render(result)


def render(result):
    plan=json.loads((HERE/"plan.json").read_bytes())
    h=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>557번 대비 연금복권 2,000개 실험</title>
<style>
body{font:16px system-ui,sans-serif;color:#20362f;background:#f4f8f6;max-width:1250px;margin:34px auto;padding:0 16px}
table{border-collapse:collapse;width:100%;background:white}td,th{text-align:left;padding:8px;border-bottom:1px solid #d7e3dc}
th{background:#e3efe8}h2{margin-top:38px}p{line-height:1.55}a{color:#145a40}
</style><h1>557번 대비 연금복권 2,000개 실험</h1>
<p>첫 5개에서 일반 7등 이상 평균 개수와 1등 번호 여섯 자리의 동시 성과를 확인했습니다. 공통 157~341회와 세 시드, 추가 342~344회는 따로 집계했습니다.</p>"""]
    def row(fields,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in fields)+"</tr>"
    def table(cols):
        return "<table><thead>"+row(cols,"th")+"</thead><tbody>"
    close="</tbody></table>"
    h.extend(["<h2>첫 5개 · 557번 대조</h2>",
              table(["방법","구간","일반 7등 이상 평균","합계","6등 이상","5등 이상","일반 여섯 자리"])])
    select={"557번":result["reference_557"],"511번":result["reference_511"]}
    for label,name in (("training_joint","앞 구간에서 두 목표 충족"),("all_joint","전체에서 두 목표 충족"),("frequency","전체 평균 최고")):
        if (i:=result["candidates"][label]) is not None:
            select[f"새 {i}번 · {name}"]=result["cases"][i]
    for label,groups in select.items():
        for block,title in (("common","157~341회 전체"),("selection","157~279회 · 시드 1·2"),
                            ("late","280~341회 · 시드 1·2"),("seed3","157~341회 · 시드 3"),("new","342~344회")):
            v=groups["5"][block]
            h.append(row([label,title,f"{v['regular_mean']:.3f}",f"{v['regular']}/{v['conditions']}",
                          v["sixth"],v["fifth"],v["exact"]]))
    h.extend([close,"<h2>최종 여섯 자리 일치</h2>",
              table(["구분","케이스","회차","시드·유형","번호","원본 순번","압축 순번","발급 순번"])])
    for field,label in (("exact","일반"),("bonus","보너스")):
        for e in result[field]:
            number=f"{e['group']}조 {e['number']}" if label=="일반" else e["number"]
            h.append(row([label,"557 대조" if e["case"]==CONTROL else e["case"],e["round"],e["context"],
                          number,e["raw_position"],e["short_position"],e["issue_position"]]))
    h.extend([close,"<h2>2,000개 전체</h2><p>구간별 결과와 557번과의 차이는 <a href='results.json'>전체 채점 파일</a>에 있습니다.</p>",
              table(["케이스","원본","압축","끝자리 분포","발급","일반 평균","여섯 자리"])])
    for i,c in result["cases"].items():
        n=i-1
        v=c["5"]["common"]
        h.append(row([i,plan["raw"][n//200],plan["short"][n%200//20],plan["profile"][n%20//4],plan["pick"][n%4],
                      f"{v['regular_mean']:.3f}",v["exact"]]))
    h.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(h))


if __name__=="__main__":
    score()
