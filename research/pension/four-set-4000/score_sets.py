"""Count regular prize-winning sets at the two equal purchase budgets."""
from collections import Counter
import gzip
from html import escape
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"joint-557-2000"
SOURCE=HERE.parent/"regular-hit-1000"
sys.path.insert(0,str(SOURCE))
from score_1000 import (
    Metrics, SECTIONS, HEADER, NONE, PAIR, ROUNDS, SEGMENTS, STAGES, audit_picks,
    digest, official, read_stages, summary, unpack_numbers,
)

ARMS=range(1,4001)
REFERENCES={4001:"557번",4002:"585번"}
BUDGETS=(4,5)
BLOCKS=("common","selection","late","seed3","new")


def make_book():
    return {s+str(n):Metrics() for s in SEGMENTS[:3] for n in BUDGETS}


def measure(book):
    return {str(n):{block:summary(book,n,*SECTIONS[block]) for block in BLOCKS} for n in BUDGETS}


def compare(candidate,baseline,n,block):
    seeds,window=SECTIONS[block]
    observations=[]
    first=[candidate[s+str(n)].regular[window] for s in seeds]
    last=[baseline[s+str(n)].regular[window] for s in seeds]
    for x,y in zip(zip(*first),zip(*last),strict=True):
        observations.append((sum(x)-sum(y))/len(seeds))
    size=len(observations)
    rng=random.Random(20261203)
    attempts=sorted(sum(observations[rng.randrange(size)] for _ in observations)/size for _ in range(4000))
    return dict(delta=sum(observations)/size,rounds=size,interval95=[attempts[100],attempts[3899]])


def score():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    assert manifest["novel_cases"]==4000
    assert all(digest(HERE.parent/name)==h for name,h in manifest["source_sha256"].items())
    frozen=HERE/"frozen.bin.gz"
    assert digest(frozen)==manifest["frozen_sha256"]
    assert digest(SOURCE/"official-draws.json")==manifest["official_sha256"]
    if any((HERE/name).exists() for name in ("results.json","comparison.html")):
        raise FileExistsError("채점 결과를 덮어쓸 수 없습니다.")
    draws=official()
    past={int(draws[r][1]) for r in range(1,157)}
    books={arm:make_book() for arm in range(1,4003)}
    hits,bonuses=[],[]
    verified=Counter()
    stage_rounds={s:set() for s in STAGES}
    with gzip.open(frozen,"rb") as file:
        for r in ROUNDS:
            group,winner,bonus=draws[r]
            winner,bonus=int(winner),int(bonus)
            for context,seg in enumerate(SEGMENTS[:3]):
                assert HEADER.unpack(file.read(HEADER.size))==(r,context)
                raw,short=read_stages(file,past,winner,bonus)
                registered=set()
                for arm,book in books.items():
                    ids=(PAIR.unpack(file.read(PAIR.size)),PAIR.unpack(file.read(PAIR.size)))
                    picks=unpack_numbers(file)
                    assert len(picks)<=5
                    pools=[]
                    for i,(raw_id,short_id) in enumerate(ids):
                        if raw_id==NONE:
                            assert i==1 and not picks and short_id==NONE
                            pools.append((None,[],[]))
                            continue
                        opposite,original,_,raw_score=raw[raw_id]
                        assert opposite==(-1 if i==0 else picks[0])
                        if arm in ARMS and raw_score[0]==6:
                            stage_rounds["raw"].add(r)
                        if short_id==NONE:
                            assert len(original)<250
                            pools.append((None,original,[]))
                            continue
                        parent,shortlist,short_score=short[short_id]
                        assert parent==raw_id
                        if arm in ARMS and short_score[0]==6:
                            stage_rounds["short"].add(r)
                        pools.append((None,original,shortlist))
                    key=(ids[0][1],ids[1][1],tuple(picks))
                    if key not in registered:
                        audit_picks(pools,picks)
                        registered.add(key)
                    for size in BUDGETS:
                        book[seg+str(size)].add(r-157,picks[:size],winner,bonus,size)
                    for number,events in ((winner,hits),(bonus,bonuses)):
                        if number not in picks:
                            continue
                        pos=picks.index(number)
                        _,original,shortlist=pools[pos%2]
                        events.append(dict(case=arm,round=r,context=seg,group=int(group),number=f"{number:06d}",
                                           raw_position=original.index(number)+1,
                                           short_position=shortlist.index(number)+1,issue_position=pos+1,
                                           complete=len(picks)))
                    if arm in ARMS:
                        verified["rows"]+=1
                        verified["raw_completed"]+=all(len(p[1])==250 for p in pools)
                        verified["short_completed"]+=all(len(p[2])==50 for p in pools)
                        verified["four_completed"]+=len(picks)>=4
                        verified["five_completed"]+=len(picks)==5
                        if winner in picks: stage_rounds["final"].add(r)
            past.add(winner)
            if (r-156)%47==0:
                print(f"4·5세트 채점 완료 {r}회",flush=True)
        assert file.read(1)==b""
    assert verified["rows"]==2256000
    before=json.loads((PREVIOUS/"results.json").read_bytes())
    refs={label:measure(books[i]) for i,label in REFERENCES.items()}
    assert refs["557번"]["5"]==before["reference_557"]["5"]
    assert refs["585번"]["5"]==before["cases"]["585"]["5"]
    scores={i:measure(books[i]) for i in ARMS}
    base=refs["557번"]
    qualified={}
    def rank(i,block):
        four,five=(scores[i][str(n)][block] for n in BUDGETS)
        return four["regular"],five["regular"],four["exact"],four["fifth"],five["exact"],-i

    for block in BLOCKS:
        qualified[block]={}
        for limit in BUDGETS:
            qualified[block][limit]=sorted([
                i for i in ARMS if scores[i]["4"][block]["regular"]>base["4"][block]["regular"]
                and scores[i]["5"][block]["regular"]>base["5"][block]["regular"]
                and scores[i][str(limit)][block]["exact"]>0
            ],key=lambda i:rank(i,block),reverse=True)
    best={
        "selected_in_advance":next(iter(qualified["selection"][5]),None),
        "joint_four":next(iter(qualified["common"][4]),None),
        "joint_five":next(iter(qualified["common"][5]),None),
        "max_four":max(ARMS,key=lambda i:rank(i,"common")),
        "max_five":max(ARMS,key=lambda i:(scores[i]["5"]["common"]["regular"],rank(i,"common"))),
    }
    paired={i:{str(n):{s:compare(books[i],books[4001],n,s) for s in ("common","late","seed3")}
               for n in BUDGETS}
            for i in dict.fromkeys(best.values()) if i is not None}
    report=dict(cases=scores,references=refs,qualified=qualified,best=best,paired_vs_557=paired,
                exact_stage_rounds={k:sorted(v) for k,v in stage_rounds.items()},exact=hits,bonus=bonuses,
                verified=verified,frozen_sha256=manifest["frozen_sha256"],scorer_sha256=digest(Path(__file__)))
    with (HERE/"results.json").open("x") as f:
        json.dump(report,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    render(report)


def methods(case,groups):
    i=case-1
    family=groups[i//2000]
    return [family["label"],family["raw"][i%2000//200],family["short"][i%200//20],
            family["profile"][i%20//4],family["pick"][i%4]]


def render(report):
    groups=json.loads((HERE/"plan.json").read_bytes())["families"]
    h=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 4·5세트 4,000개 비교</title>
<style>
body{font:16px system-ui,sans-serif;color:#1c342c;background:#f4f8f6;max-width:1300px;margin:30px auto;padding:0 16px}
table{border-collapse:collapse;background:#fff;width:100%}td,th{text-align:left;padding:8px;border-bottom:1px solid #d7e3dc}
th{background:#e6efe9}p{line-height:1.55}h2{margin-top:34px}a{color:#16593e}
</style><h1>연금복권 4·5세트 4,000개 비교</h1>
<p>157~341회와 세 시드로 비교하고, 추가 342~344회를 따로 표시했습니다. 같은 여섯 자리의 1~5조는 한 세트입니다.</p>"""]
    def row(cols,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in cols)+"</tr>"
    def table(headers):
        return "<table><thead>"+row(headers,"th")+"</thead><tbody>"
    close="</tbody></table>"
    h.extend(["<h2>4세트와 5세트 비교</h2>",table(["방법","구간","세트 수","7등 이상 평균","한 세트 이상","6등 이상","5등 이상","1등 여섯 자리"])])
    choice=report["references"].copy()
    for flag,caption in (("selected_in_advance","앞 구간 선정"),("joint_four","4세트 두 목표"),("joint_five","5세트 두 목표"),
                         ("max_four","4세트 평균 최고"),("max_five","5세트 평균 최고")):
        i=report["best"][flag]
        if i is not None: choice[f"{i}번 · {caption}"]=report["cases"][i]
    for title,results in choice.items():
        for size,blocks in results.items():
            for block,scope in (("common","공통"),("late","뒤 62회"),("seed3","시드 3"),("new","추가 3회")):
                v=blocks[block]
                h.append(row([title,scope,size,f"{v['regular_mean']:.3f}",f"{v['any']}/{v['conditions']} ({v['any_rate']:.1%})",
                              v["sixth"],v["fifth"],v["exact"]]))
    h.extend([close,"<h2>발급 순서로 본 여섯 자리</h2>",
              table(["구분","케이스","회차","조건","번호","250개 순번","50개 순번","발급 순번"])])
    for name,label in (("exact","일반"),("bonus","보너스")):
        for e in report[name]:
            number=f"{e['group']}조 {e['number']}" if name=="exact" else e["number"]
            h.append(row([label,REFERENCES.get(e["case"],e["case"]),e["round"],e["context"],number,
                          e["raw_position"],e["short_position"],e["issue_position"]]))
    h.extend([close,"<h2>4,000개 전체</h2><p>구간·등수별 세부 결과는 <a href='results.json'>전체 채점 기록</a>에 있습니다.</p>",
              table(["케이스","계열","원본","압축","끝자리 방식","발급","4세트 평균","5세트 평균","4세트 여섯 자리","5세트 여섯 자리"])])
    for i,r in report["cases"].items():
        a,b=(r[str(n)]["common"] for n in BUDGETS)
        h.append(row([i,*methods(i,groups),f"{a['regular_mean']:.3f}",f"{b['regular_mean']:.3f}",a["exact"],b["exact"]]))
    h.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(h))


if __name__=="__main__":
    score()
