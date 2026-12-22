"""Compare deduplicated four-set frequencies and retain the five-set outcomes."""
from array import array
from collections import Counter
import gzip
from html import escape
import json
from pathlib import Path
import random
from struct import Struct
import sys

from replay import HERE, PRIOR, digest

NEW=128_000
REFS={128_001:("557번",64_001),128_002:("585번",64_002),128_003:("13513번",13_513)}
ALL=NEW+len(REFS)
BLOCKS={"common":555,"selection":246,"late":124,"seed3":185,"new":9}
PERIODS=tuple(BLOCKS)
FIELDS=("regular","any","sixth","fifth","exact","bonus","distinct","complete")
WIDTH=2*len(PERIODS)*len(FIELDS)


def check_inputs():
    audit=json.loads((HERE/"audit.json").read_bytes())
    generation=json.loads((HERE/"generation.json").read_bytes())
    previous=json.loads((PRIOR/"audit.json").read_bytes())
    assert generation["frozen_sha256"]==audit["frozen_sha256"]
    assert previous["frozen_sha256"]==audit["prior_frozen_sha256"]
    assert generation["official_sha256"]==audit["official_sha256"]==previous["official_sha256"]
    for key in ("output_sha256","source_sha256"):
        assert all(digest(HERE/name)==expected for name,expected in audit[key].items())
    assert digest(PRIOR/"audit.bin.gz")==previous["binary_sha256"]


def stats_at(scores,arm,size,block):
    start=(arm-1)*WIDTH+((size-4)*len(PERIODS)+PERIODS.index(block))*len(FIELDS)
    return scores[start:start+len(FIELDS)]


def unpack_score(scores,arm):
    return {str(size):{
        block:dict(conditions=n,**dict(zip(FIELDS,stats_at(scores,arm,size,block),strict=True)))
        for block,n in BLOCKS.items()
    } for size in (4,5)}


def read_scores():
    header=Struct(">III")
    with gzip.open(HERE/"audit.bin.gz","rb") as file:
        assert header.unpack(file.read(header.size))==(ALL,len(PERIODS),len(FIELDS))
        values=array("I")
        values.frombytes(file.read(ALL*WIDTH*4))
        if sys.byteorder=="little": values.byteswap()
        hits=file.read()
    assert len(values)==ALL*WIDTH and len(hits)==564*ALL
    with gzip.open(PRIOR/"audit.bin.gz","rb") as old:
        assert header.unpack(old.read(header.size))==(64_003,len(PERIODS),len(FIELDS))
        for arm,(_,ref) in REFS.items():
            offset=(arm-1)*WIDTH
            old.seek(header.size+(ref-1)*WIDTH*4)
            expected=array("I")
            expected.frombytes(old.read(WIDTH*4))
            if sys.byteorder=="little": expected.byteswap()
            assert values[offset:offset+WIDTH]==expected, f"기준 방식 점수 불일치 {arm}"
    return values,hits


def read_duplicates():
    maps=[{},{}]
    with (HERE/"duplicates.tsv").open() as file:
        assert next(file)=="case\tfirst4\tfirst5\n"
        for expected,line in enumerate(file,1):
            arm,*reps=line.strip().split("\t")
            assert int(arm)==expected
            for by,repeated in zip(maps,reps,strict=True):
                by[expected]=repeated
        assert len(maps[0])==ALL==len(maps[1])
    return maps


def read_events():
    stage={key:[] for key in ("raw","short","final")}
    events={key:[] for key in ("exact","bonus")}
    counts={}
    with (HERE/"audit-events.tsv").open() as file:
        for line in file:
            kind,*parts=line.rstrip("\n").split("\t")
            row=list(map(int,parts))
            if kind=="counts":
                counts=dict(zip(("records","raw_complete","short_complete","four_complete","five_complete"),row,strict=True))
            elif kind=="stage":
                for key,has_winner in zip(stage,row[1:],strict=True):
                    if has_winner: stage[key].append(row[0])
            else:
                case,round,context,group,n,raw,short,issue,complete=row
                events[kind].append(dict(case=case,round=round,seed=context+1,group=group,number=f"{n:06d}",
                                         raw_position=raw,short_position=short,issue_position=issue,complete=complete))
    assert counts["records"]==NEW*564
    return stage,events,counts


def paired(hits,arm,size,block):
    scopes={"common":(range(157,342),(0,1,2)),
            "late":(range(280,342),(0,1)),
            "seed3":(range(157,342),(2,))}
    rounds,seeds=scopes[block]
    def regular(value):
        return value&15 if size==4 else value>>4
    day=[]
    for draw in rounds:
        diffs=[]
        for seed in seeds:
            offset=((draw-157)*3+seed)*ALL-1
            diffs.append(regular(hits[offset+arm])-regular(hits[offset+128_002]))
        day.append(sum(diffs)/len(seeds))
    n=len(day)
    rng=random.Random(1280002026)
    samples=sorted(sum(day[rng.randrange(n)] for _ in day)/n for _ in range(4000))
    return dict(diff=sum(day)/n,rounds=n,unadjusted95=[samples[100],samples[3899]])


def method(plan,arm):
    family=0 if arm<=48_000 else 1 if arm<=96_000 else 2
    spec=plan["design"][family]
    index=arm-spec["start"]
    mode=index%400
    return [spec["name"],plan["raw"][family][index//4000],plan["short"][family][index%4000//400],
            plan["forecast"][mode//20],plan["pick"][mode%20]]


def summarize():
    outputs=[HERE/name for name in ("results.json","comparison.html","scores.jsonl.gz")]
    if any(p.exists() for p in outputs): raise FileExistsError("이미 보존된 집계입니다.")
    check_inputs()
    scores,hits=read_scores()
    four,five=read_duplicates()
    stage,events,verified=read_events()
    candidates=range(1,NEW+1)
    unique=[i for i in candidates if five[i]==f"new:{i}"]
    unique4={i for i in unique if four[i]==f"new:{i}"}
    duplicates={str(size):dict(Counter(("own" if target[i]==f"new:{i}" else target[i].split(":")[0])
                                       for i in candidates))
                for size,target in ((4,four),(5,five))}
    assert len(unique)==duplicates["5"]["own"]
    assert len(unique4)==duplicates["4"]["own"]
    assert set(unique4)<=set(unique)

    refs={name:unpack_score(scores,i) for i,(name,_) in REFS.items()}
    def improves(i,size,block):
        regular,any_hit,*_=stats_at(scores,i,size,block)
        base=refs["585번"][str(size)][block]
        return regular>base["regular"] and any_hit>base["any"]

    def rank(i,size,block):
        regular,_,_,fifth,exact,*_=stats_at(scores,i,size,block)
        return regular,exact,stats_at(scores,i,5,block)[0],fifth,-i

    qualified={}
    for block in PERIODS:
        pass4=[i for i in unique if improves(i,4,block) and stats_at(scores,i,4,block)[4]]
        pass5=[i for i in unique if improves(i,5,block) and stats_at(scores,i,5,block)[4]]
        qualified[block]=dict(four=sorted(pass4,key=lambda i:rank(i,4,block),reverse=True),
                              four_distinct=sorted(set(pass4)&unique4,key=lambda i:rank(i,4,block),reverse=True),
                              five=sorted(pass5,key=lambda i:rank(i,5,block),reverse=True),
                              both=sorted((i for i in pass4 if improves(i,5,block)),key=lambda i:rank(i,4,block),reverse=True))
    common=qualified["common"]
    def first(values):
        return next(iter(values),None)
    best=dict(four=first(common["four"]),four_distinct=first(common["four_distinct"]),
              both=first(common["both"]),five=first(common["five"]),
              selected=first(qualified["selection"]["four_distinct"]),
              nearest=max((i for i in unique4 if stats_at(scores,i,4,"common")[4]),
                          key=lambda i:rank(i,4,"common"),default=None),
              highest4=max(unique4,key=lambda i:rank(i,4,"common")),
              highest5=max(unique,key=lambda i:rank(i,5,"common")))
    plan=json.loads((HERE/"plan.json").read_bytes())
    details={}
    for case in dict.fromkeys(best.values()):
        if case is not None:
            details[case]=dict(scores=unpack_score(scores,case),method=method(plan,case),
                               comparison={str(size):{block:paired(hits,case,size,block)
                                                     for block in ("common","late","seed3")} for size in (4,5)})
    exact=[e for e in events["exact"] if e["case"] in REFS or five[e["case"]]==f"new:{e['case']}"]
    result=dict(references=refs,best=best,details=details,qualified=qualified,deduplication=duplicates,verified=verified,
                exact=exact,stage_rounds=stage,
                qualified_by_family=dict(Counter(method(plan,i)[0] for i in common["four_distinct"])),
                discarded_matching_four=sum(improves(i,4,"common") and stats_at(scores,i,4,"common")[4]>0
                                             for i in candidates if five[i]!=f"new:{i}"),
                summarizer_sha256=digest(Path(__file__)))
    with outputs[0].open("x") as file:
        json.dump(result,file,separators=(",",":"),ensure_ascii=False)
        file.write("\n")
    render(result,outputs[1])
    with gzip.open(outputs[2],"xt",compresslevel=4) as file:
        file.write(json.dumps(dict(blocks=BLOCKS,fields=FIELDS,order="4세트 5개 구간, 이어서 5세트 5개 구간"))+"\n")
        for i in range(1,ALL+1):
            start=(i-1)*WIDTH
            row=[i,four[i],five[i],*scores[start:start+WIDTH]]
            file.write(json.dumps(row,separators=(",",":"))+"\n")


def render(result,output):
    page=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 128,000개 실험</title>
<style>
body{font:16px system-ui,sans-serif;max-width:1150px;margin:28px auto;padding:0 20px;color:#142f28;background:#f6faf8}
table{border-collapse:collapse;background:white;width:100%}th,td{padding:7px;text-align:left;border-bottom:1px solid #dbe7e2}
th{background:#e3f1eb}h2{margin-top:32px}p{line-height:1.6}
</style><h1>연금복권 128,000개 실험</h1>
<p>585번 변형 48,000개, 13513번 변형 48,000개, 자리 조합 분산형 32,000개를 157~344회 세 시드에서 재생했습니다. 첫 4세트와 첫 5세트의 발급 순서를 대조했습니다.</p>"""]
    def row(values,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(value))}</{tag}>" for value in values)+"</tr>"
    def table(head):
        page.extend(("<table><thead>",row(head,"th"),"</thead><tbody>"))
    end="</tbody></table>"
    page.append("<h2>중복 확인</h2>")
    table(["발급 구간","별도 발급 순서","이전 실험과 중복","이번 실험 안에서 중복"])
    for size,by in result["deduplication"].items():
        page.append(row([size,f'{by.get("own",0):,}',f'{by.get("previous",0):,}',f'{by.get("new",0):,}']))
    page.append(end)
    page.append("<h2>첫 4·5세트 성적</h2>")
    table(["방식","구간","발급 수","7등 이상 평균","한 번 이상","6등 이상","5등 이상","1등 번호"])
    entries=result["references"].copy()
    for arm,detail in result["details"].items():
        entries[str(arm)+"번"]=detail["scores"]
    for name,counts in entries.items():
        for size,by in counts.items():
            for block,label in zip(PERIODS,("157~341회","앞 123회","뒤 62회","시드 3","342~344회"),strict=True):
                v=by[block];n=v["conditions"]
                page.append(row([name,label,size,f"{v['regular']/n:.3f}",f"{v['any']}/{n} ({v['any']/n:.1%})",
                                 v["sixth"],v["fifth"],v["exact"]]))
    page.append(end)
    page.append("<h2>주요 후보 설정</h2>")
    table(["번호","계열","원본","압축","끝자리","발급"])
    for arm,value in result["details"].items():
        page.append(row([arm,*value["method"]]))
    page.append(end)
    page.append("<h2>1등 번호의 발급 경로</h2>")
    table(["번호","회차","시드","당첨번호","원본 위치","압축 위치","발급 위치"])
    for e in result["exact"]:
        case=REFS[e["case"]][0] if e["case"] in REFS else e["case"]
        page.append(row([case,e["round"],e["seed"],f'{e["group"]}조 {e["number"]}',
                         e["raw_position"],e["short_position"],e["issue_position"]]))
    page.extend([end,"""<p><a href="results.json">주요 결과와 구간별 비교</a> · <a href="scores.jsonl.gz">전체 점수</a> · <a href="duplicates.tsv">중복 대조표</a></p>"""])
    with output.open("x") as file:
        file.write("\n".join(page))


if __name__=="__main__":
    summarize()
