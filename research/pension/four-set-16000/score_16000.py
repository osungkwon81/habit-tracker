"""Validate frozen lists and compare the same first four and five sets with case 585."""
from array import array
from collections import Counter
import gzip
from html import escape
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"four-set-4000"
sys.path.insert(0,str(PRIOR))
from score_sets import HEADER, PAIR, NONE, ROUNDS, SEGMENTS, STAGES, BUDGETS, BLOCKS, make_book, measure, compare
from score_1000 import digest, official, unpack_numbers
from score_staged import RAW, read_count

ARMS=range(1,16001)
REF={16001:"557번",16002:"585번",16003:"319번"}
MASK=0x111111


def packed_digits():
    bcd=array("I",[0])*1_000_000
    for n in range(1,len(bcd)):
        bcd[n]=(bcd[n//10]<<4)+(n%10)
    return bcd


def different(a,b,bcd):
    x=bcd[a]^bcd[b]
    return ((x|(x>>1)|(x>>2)|(x>>3))&MASK).bit_count()


def audit_picks(lists,picks,bcd):
    seen=set()
    prior=[]
    used=[0]*10
    for position,n in enumerate(picks):
        shortlist=lists[position%2]
        assert n in shortlist and n not in seen
        suffixes={m%100 for m in prior[-3:]}
        assert n%100 not in suffixes
        if prior:
            other=prior[-1]
            assert n%10!=other%10 and different(n,other,bcd)>=3
            if used[n%10]:
                assert not any(used[m%10]<used[n%10] and m not in seen and m%100 not in suffixes
                               and m%10!=other%10 and different(m,other,bcd)>=3 for m in shortlist)
        prior.append(n)
        seen.add(n)
        used[n%10]+=1


def read_candidate_lists(file,past,winner,bcd):
    raw,short=[],[]
    for _ in range(read_count(file)):
        opposite,attempts=RAW.unpack(file.read(RAW.size))
        nums=unpack_numbers(file)
        members=set(nums)
        assert 0<=len(nums)<=250 and len(nums)<=attempts<=20000 and len(members)==len(nums)
        assert all(0<=x<1_000_000 and x not in past for x in nums)
        if opposite>=0:
            assert all(x%10!=opposite%10 and different(x,opposite,bcd)>=3 for x in nums)
        raw.append((opposite,nums,members,winner in members))
    for _ in range(read_count(file)):
        parent=read_count(file)
        nums=unpack_numbers(file)
        assert len(raw[parent][1])==250 and len(nums)==50 and len(set(nums))==50 and set(nums)<=raw[parent][2]
        short.append((parent,nums,winner in nums))
    return raw,short


def write_metrics(case,seg,i,picks,winner,bonus):
    metrics=[0]*5
    endings=set()
    for j,n in enumerate(picks,1):
        metrics[0]+=n%10==winner%10
        metrics[1]+=n%100==winner%100
        metrics[2]+=n%1000==winner%1000
        metrics[3]+=n==winner
        metrics[4]+=n==bonus
        endings.add(n%10)
        if j in (4,5):
            row=case[seg+str(j)]
            row.regular[i],row.sixth[i],row.fifth[i],row.exact[i],row.bonus[i]=metrics
            row.coverage[i]=len(endings)
            row.complete[i]=1


def evaluate():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    assert manifest["novel_cases"]==16000
    assert all(digest(HERE.parent/name)==h for name,h in manifest["source_sha256"].items())
    frozen=HERE/"frozen.bin.gz"
    assert digest(frozen)==manifest["frozen_sha256"]
    assert digest(HERE.parent/"regular-hit-1000/official-draws.json")==manifest["official_sha256"]
    if any((HERE/n).exists() for n in ("results.json","comparison.html")):
        raise FileExistsError("채점 자료가 이미 있습니다.")
    data=official()
    prior={int(data[r][1]) for r in range(1,157)}
    books={arm:make_book() for arm in range(1,16004)}
    issues=[]
    bonuses=[]
    stage_rounds={stage:set() for stage in STAGES}
    count=Counter()
    bcd=packed_digits()
    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            group,ordinary,bonus=data[r]
            ordinary,bonus=int(ordinary),int(bonus)
            for context,seg in enumerate(SEGMENTS[:3]):
                assert HEADER.unpack(f.read(HEADER.size))==(r,context)
                raw,short=read_candidate_lists(f,prior,ordinary,bcd)
                audited=set()
                for arm,book in books.items():
                    links=(PAIR.unpack(f.read(PAIR.size)),PAIR.unpack(f.read(PAIR.size)))
                    picks=unpack_numbers(f)
                    assert len(picks)<=5
                    sources,shortlists=[],[]
                    for slot,(raw_id,short_id) in enumerate(links):
                        if raw_id==NONE:
                            assert slot==1 and not picks and short_id==NONE
                            sources.append([])
                            shortlists.append([])
                            continue
                        opposite,source,_,raw_hit=raw[raw_id]
                        assert opposite==(-1 if slot==0 else picks[0])
                        sources.append(source)
                        if arm<=16000 and raw_hit:
                            stage_rounds["raw"].add(r)
                        if short_id==NONE:
                            assert len(source)<250
                            shortlists.append([])
                            continue
                        parent,values,hit=short[short_id]
                        assert parent==raw_id
                        shortlists.append(values)
                        if arm<=16000 and hit:
                            stage_rounds["short"].add(r)
                    key=(links[0][1],links[1][1],tuple(picks))
                    if key not in audited:
                        audit_picks(shortlists,picks,bcd)
                        audited.add(key)
                    write_metrics(book,seg,r-157,picks,ordinary,bonus)
                    for number,table in ((ordinary,issues),(bonus,bonuses)):
                        if number not in picks: continue
                        pos=picks.index(number)
                        table.append(dict(case=arm,round=r,context=seg,group=int(group),number=f"{number:06d}",
                                          raw_position=sources[pos%2].index(number)+1,
                                          short_position=shortlists[pos%2].index(number)+1,
                                          issue_position=pos+1,completed=len(picks)))
                    if arm<=16000:
                        count["rows"]+=1
                        count["raw_completed"]+=all(len(values)==250 for values in sources)
                        count["short_completed"]+=all(len(values)==50 for values in shortlists)
                        count["four_completed"]+=len(picks)>=4
                        count["five_completed"]+=len(picks)==5
                        if ordinary in picks: stage_rounds["final"].add(r)
            prior.add(ordinary)
            if (r-156)%47==0:
                print(f"4·5세트 결과 및 구조 검증 {r}회 완료",flush=True)
        assert f.read(1)==b""
    assert count["rows"]==9024000

    previous=json.loads((HERE.parent/"four-set-8000/results.json").read_bytes())
    references={label:measure(books[arm]) for arm,label in REF.items()}
    assert references["557번"]==previous["control"]["557번"]
    assert references["585번"]==previous["control"]["585번"]
    assert references["319번"]==previous["cases"]["319"]
    base=references["585번"]
    cases={i:measure(books[i]) for i in ARMS}

    def rate(i,n,block):
        return cases[i][str(n)][block]
    def higher(i,n,block):
        row,ref=rate(i,n,block),base[str(n)][block]
        return row["regular"]>ref["regular"] and row["any"]>ref["any"]
    def rank(i,n,block):
        row=rate(i,n,block)
        return row["regular"],rate(i,4,block)["exact"],rate(i,5,block)["regular"],row["fifth"],-i
    qualified={}
    for block in BLOCKS:
        four=[i for i in ARMS if higher(i,4,block) and rate(i,4,block)["exact"]]
        five=[i for i in ARMS if higher(i,5,block) and rate(i,5,block)["exact"]]
        both=[i for i in four if higher(i,5,block)]
        qualified[block]={
            "four":sorted(four,key=lambda i:rank(i,4,block),reverse=True),
            "five":sorted(five,key=lambda i:rank(i,5,block),reverse=True),
            "both":sorted(both,key=lambda i:rank(i,4,block),reverse=True)
        }
    def first(seq): return seq[0] if seq else None
    best={
        "selected":first(qualified["selection"]["four"]),
        "four_joint":first(qualified["common"]["four"]),
        "five_joint":first(qualified["common"]["five"]),
        "both":first(qualified["common"]["both"]),
        "highest_four":max(ARMS,key=lambda i:rank(i,4,"common")),
        "highest_five":max(ARMS,key=lambda i:rank(i,5,"common")),
    }
    paired={i:{str(n):{block:compare(books[i],books[16002],n,block) for block in ("common","late","seed3")}
               for n in BUDGETS} for i in dict.fromkeys(best.values()) if i is not None}
    result=dict(cases=cases,control=references,best=best,qualified=qualified,paired_vs_585=paired,
                exact=issues,bonus=bonuses,stages={k:sorted(v) for k,v in stage_rounds.items()},verified=count,
                frozen_sha256=manifest["frozen_sha256"],scorer_sha256=digest(Path(__file__)))
    with (HERE/"results.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    render(result)


def family(case):
    return 0 if case<=6000 else 1 if case<=12000 else 2


def render(result):
    plan=json.loads((HERE/"plan.json").read_bytes())
    h=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>4세트 기준 연금복권 16,000개 비교</title>
<style>
body{font:16px system-ui,sans-serif;color:#1c352c;background:#f5f9f6;margin:28px auto;padding:0 20px;max-width:1240px}
h2{margin-top:32px}p{line-height:1.55}table{border-collapse:collapse;width:100%;background:#fff}td,th{padding:8px;border-bottom:1px solid #d4e0d7;text-align:left}
th{background:#e3efe8}a{color:#175f45}
</style><h1>4세트 기준 연금복권 16,000개 비교</h1>
<p>585번 변형 6,000개 · 319번 변형 6,000개 · 별도 구조 4,000개</p>
<p>1~5조의 같은 여섯 자리를 한 세트로 세었습니다. 157~341회 공통 세 시드와 추가 342~344회에서 같은 다섯 후보의 앞 네 개도 채점했습니다.</p>"""]
    def row(cols,tag="td"): return "<tr>"+"".join(f"<{tag}>{escape(str(c))}</{tag}>" for c in cols)+"</tr>"
    def table(cols): return "<table><thead>"+row(cols,"th")+"</thead><tbody>"
    close="</tbody></table>"
    h.extend(["<h2>4세트와 5세트 결과</h2>",
              table(["방법","구간","세트 수","7등 이상 평균","하나 이상","6등 이상","5등 이상","일반 여섯 자리"])])
    groups=result["control"].copy()
    captions={"selected":"앞 구간 선정","four_joint":"4세트 두 목표","five_joint":"5세트 두 목표","both":"4·5세트 평균 및 4세트 여섯 자리",
              "highest_four":"4세트 평균 최고","highest_five":"5세트 평균 최고"}
    for label,i in result["best"].items():
        if i is not None: groups[f"{i}번 · {captions[label]}"]=result["cases"][i]
    for label,record in groups.items():
        for size,values in record.items():
            for key,area in (("common","공통"),("selection","앞 123회"),("late","뒤 62회"),("seed3","시드 3"),("new","추가 3회")):
                v=values[key]
                h.append(row([label,area,size,f"{v['regular_mean']:.3f}",f"{v['any']}/{v['conditions']} ({v['any_rate']:.1%})",
                              v["sixth"],v["fifth"],v["exact"]]))
    h.extend([close,"<h2>최종 번호 추적</h2>",table(["일반·보너스","케이스","회차","시드","번호","250개 순번","50개 순번","발급 순번"])])
    for field,label in (("exact","일반"),("bonus","보너스")):
        for e in result[field]:
            number=f"{e['group']}조 {e['number']}" if field=="exact" else e["number"]
            h.append(row([label,REF.get(e["case"],e["case"]),e["round"],e["context"],number,e["raw_position"],
                          e["short_position"],e["issue_position"]]))
    h.extend([close,"<h2>16,000개 전체</h2><p>같은 회차별 검정과 등수별 수치는 <a href='results.json'>전체 결과</a>를 확인하세요.</p>",
              table(["케이스","계열","원본","압축","끝자리 계획","발급","4세트 평균","5세트 평균","4세트 여섯 자리","5세트 여섯 자리"])])
    for i,case in result["cases"].items():
        f=family(i)
        item=plan["matrix"][f]
        local=i-item["start"]
        block=item["profiles"]*item["choices"]
        a,b=(case[str(n)]["common"] for n in BUDGETS)
        h.append(row([i,item["name"],plan["source"][f][local//(10*block)],plan["short"][f][local%(10*block)//block],
                      plan["priority"][local%block//item["choices"]],plan["pick"][local%item["choices"]],
                      f"{a['regular_mean']:.3f}",f"{b['regular_mean']:.3f}",a["exact"],b["exact"]]))
    h.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(h))


if __name__=="__main__":
    evaluate()
