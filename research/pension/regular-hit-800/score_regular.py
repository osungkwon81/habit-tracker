"""Score frozen picks on ordinary suffix counts, with bonuses and exact matches separate."""
from collections import Counter
import gzip
from html import escape
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"staged-coverage-800"
BASE=HERE.parent/"portfolio-followup-100"
APP=HERE.parent/"filter-relaxation-100"
sys.path.insert(0,str(PRIOR))
from score_staged import audit_picks, read_stages, HEADER, PAIR, RAW, NONE, read_count, unpack_numbers
from run import checked_draws,digest
from score import SEGMENTS, STAGES, SIZES, threshold

ROUNDS=range(157,342)
N=len(ROUNDS)
EARLY=123
ARMS=range(1,801)


class Metrics:
    def __init__(self):
        self.regular=bytearray(N)
        self.sixth=bytearray(N)
        self.fifth=bytearray(N)
        self.exact=bytearray(N)
        self.bonus=bytearray(N)
        self.coverage=bytearray(N)
        self.complete=bytearray(N)

    def add(self, i, numbers, n, b, size):
        if len(numbers)<size:
            return
        self.complete[i]=1
        self.regular[i]=sum(x%10==n%10 for x in numbers)
        self.sixth[i]=sum(x%100==n%100 for x in numbers)
        self.fifth[i]=sum(x%1000==n%1000 for x in numbers)
        self.exact[i]=n in numbers
        self.bonus[i]=b in numbers
        self.coverage[i]=len({n%10 for n in numbers})


def metrics():
    return {name+str(size):Metrics() for i,name in enumerate(SEGMENTS)
            for size in ((1,) if i>=3 else SIZES)}


def bank():
    return {arm:metrics() for arm in ARMS}


def record(book,seg,r,picks,n,b):
    for size in ((1,) if seg in SEGMENTS[3:] else SIZES):
        book[seg+str(size)].add(r-157,picks[:size],n,b,size)


def app_controls(history,manifest):
    frozen=APP/"frozen.jsonl.gz"
    assert digest(frozen)==manifest["app_and_uniform_sha256"]
    controls={36:metrics(),-999:metrics()}
    seen=set()
    with gzip.open(frozen,"rb") as f:
        for raw in f:
            if b'"arm":36' not in raw and b'"arm":-999' not in raw:
                continue
            row=json.loads(raw)
            arm,seg,r=row["arm"],row["segment"],row["round"]
            if arm not in controls or r not in ROUNDS or seg not in (*SEGMENTS[:3],"historical"):
                continue
            if seg=="historical":
                seg={"APPEARED":"appeared","COLD_MIX":"cold"}[row["type"]]
                picks=[] if row["selected"] is None else [int(row["selected"])]
            else:
                picks=[int(p) for p in row["picks"]]
            key=(arm,seg,r)
            assert key not in seen and len(picks)==len(set(picks))
            seen.add(key)
            _,n,b=history[r]
            record(controls[arm],seg,r,picks,int(n),int(b))
    assert len(seen)==1850
    return controls


def previous_controls(history,manifest):
    frozen=PRIOR/"frozen.bin.gz"
    assert digest(frozen)==manifest["comparison800_sha256"]
    result=bank()
    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            _,n,b=history[r]
            n,b=int(n),int(b)
            for context,seg in enumerate(SEGMENTS):
                assert HEADER.unpack(f.read(HEADER.size))==(r,context)
                raw_count=read_count(f)
                for _ in range(raw_count):
                    assert len(f.read(RAW.size))==RAW.size
                    f.read(read_count(f)*3)
                short_count=read_count(f)
                for _ in range(short_count):
                    read_count(f)
                    f.read(read_count(f)*3)
                links=4 if context>=3 else 8
                for arm in ARMS:
                    f.read(links)
                    picks=unpack_numbers(f)
                    record(result[arm],seg,r,picks,n,b)
        assert f.read(1)==b""
    return result


def novel_cases(history,manifest):
    frozen=HERE/"frozen.bin.gz"
    assert digest(frozen)==manifest["frozen_sha256"]
    result=bank()
    trace,bonus_traces=[],[]
    all_stages={s:{k:set() for k in STAGES} for s in SEGMENTS}
    raw_counts,short_counts=Counter(),Counter()
    passed={int(history[r][1]) for r in range(1,157)}
    count=0
    with gzip.open(frozen,"rb") as f:
        for r in ROUNDS:
            group,n,b=history[r]
            n,b=int(n),int(b)
            for context,seg in enumerate(SEGMENTS):
                assert HEADER.unpack(f.read(HEADER.size))==(r,context)
                raw,short=read_stages(f,passed,n,b)
                for arm in ARMS:
                    rows=[]
                    full,trimmed=True,True
                    ids=[PAIR.unpack(f.read(PAIR.size)) for _ in range(1 if context>=3 else 2)]
                    picks=unpack_numbers(f)
                    assert len(picks)<=(1 if context>=3 else 10)
                    for t,(raw_id,short_id) in enumerate(ids):
                        if raw_id==NONE:
                            assert short_id==NONE and t==1 and not picks
                            full=trimmed=False
                            rows.append((None,[],[]))
                            continue
                        opposite,source,_,stage=raw[raw_id]
                        assert opposite==(-1 if t==0 else picks[0])
                        full=full and len(source)==250
                        if stage[0]==6:
                            all_stages[seg]["raw"].add(r)
                        if short_id==NONE:
                            assert len(source)<250
                            trimmed=False
                            rows.append((None,source,[]))
                            continue
                        parent,compression,stage=short[short_id]
                        assert parent==raw_id
                        if stage[0]==6:
                            all_stages[seg]["short"].add(r)
                        rows.append((None,source,compression))
                    audit_picks(rows,picks)
                    record(result[arm],seg,r,picks,n,b)
                    for number,events in ((n,trace),(b,bonus_traces)):
                        if number not in picks:
                            continue
                        slot=picks.index(number)
                        _,source,compression=rows[slot%2]
                        events.append(dict(case=arm,round=r,group=int(group),number=f"{number:06d}",
                                           context=seg,raw_position=source.index(number)+1,short_position=compression.index(number)+1,
                                           issue_position=slot+1,completed5=len(picks)>=5,completed10=len(picks)>=10))
                    if n in picks:
                        all_stages[seg]["final"].add(r)
                    raw_counts[seg]+=full
                    short_counts[seg]+=trimmed
                    count+=1
            passed.add(n)
            if (r-156)%50==0:
                print(f"7등 이상·여섯 자리 채점 완료 {r}회",flush=True)
        assert f.read(1)==b""
    assert count==740000
    return result,trace,bonus_traces,all_stages,count,raw_counts,short_counts


def choice(book):
    def key(arm):
        sample=[book[arm][seg+"5"] for seg in SEGMENTS[:2]]
        return tuple(sum(sum(getattr(x,feature)[:EARLY]) for x in sample) for feature in ("regular","fifth","exact"))+(-arm,)
    return max(book,key=key)


def slices(name):
    return {
        "all":(SEGMENTS[:3],slice(None)),
        "selection":(SEGMENTS[:2],slice(0,EARLY)),
        "later":(SEGMENTS[:2],slice(EARLY,None)),
        "seed3":((SEGMENTS[2],),slice(None))
    }[name]


def summary(case,size,segs,window):
    samples=[case[s+str(size)] for s in segs]
    mean_rows=sum(len(x.regular[window]) for x in samples)
    total=sum(sum(x.regular[window]) for x in samples)
    one=sum(sum(n>0 for n in x.regular[window]) for x in samples)
    return dict(conditions=mean_rows,complete=sum(sum(x.complete[window]) for x in samples),
                regular=total,regular_mean=total/mean_rows,any=one,any_rate=one/mean_rows,
                sixth=sum(sum(x.sixth[window]) for x in samples),fifth=sum(sum(x.fifth[window]) for x in samples),
                exact=sum(sum(x.exact[window]) for x in samples),bonus=sum(sum(x.bonus[window]) for x in samples),
                distinct_tail_mean=sum(sum(x.coverage[window]) for x in samples)/mean_rows)


def present(case):
    result={str(size):{name:summary(case,size,*slices(name))
                       for name in ("all","selection","later","seed3")} for size in SIZES}
    result["1"]={"all":summary(case,1,SEGMENTS[3:],slice(None))}
    return result


def holdout(case,reference,block):
    segs,window=slices(block)
    def drawmean(book):
        return [sum(v)/len(segs) for v in zip(*(book[s+"5"].regular[window] for s in segs))]
    differences=[x-y for x,y in zip(drawmean(case),drawmean(reference))]
    count=len(differences)
    rng=random.Random(80801208)
    sample=[]
    for _ in range(4000):
        sample.append(sum(differences[rng.randrange(count)] for _ in range(count))/count)
    sample.sort()
    return dict(mean=sum(differences)/count,rounds=count, interval_95=[sample[100],sample[3899]])


def run():
    manifest=json.loads((HERE/"generation.json").read_bytes())
    assert all(digest(HERE.parent/name)==hash_ for name,hash_ in manifest["sources_sha256"].items())
    official=BASE/"official-draws.json"
    assert digest(official)==manifest["official_sha256"]
    if any((HERE/p).exists() for p in ("results.json","comparison.html")):
        raise FileExistsError("채점 파일이 이미 있습니다.")
    history=checked_draws(official)
    fresh,exact,bonus,stages,rows,raw,short=novel_cases(history,manifest)
    controls=app_controls(history,manifest)
    previous=previous_controls(history,manifest)
    selected=choice(fresh)
    previous_selected=choice(previous)
    full={arm:present(case) for arm,case in fresh.items()}
    all_best=max(ARMS,key=lambda i:(full[i]["5"]["all"]["regular"],full[i]["5"]["all"]["fifth"],
                                    full[i]["5"]["all"]["exact"],-i))
    reference36=controls[36]
    verified_prior=json.loads((PRIOR/"results.json").read_bytes())
    for arm in (241,281):
        for size in SIZES:
            for seg in SEGMENTS[:3]:
                key=seg+str(size)
                assert [i+157 for i,v in enumerate(previous[arm][key].exact) if v]==verified_prior["cases"][str(arm)][key]["exact"]["final"]
    comparisons={
        "앱 36번":present(reference36), "자유 균등":present(controls[-999]),
        "이전 241번":present(previous[241]), "이전 281번":present(previous[281]),
        f"이전 지표 선정 {previous_selected}번":present(previous[previous_selected]),
        f"이번 앞 구간 선정 {selected}번":full[selected], f"이번 전체 평균 최고 {all_best}번":full[all_best]
    }
    result=dict(cases=full,picked_case=selected,full_best=all_best,previous_picked=previous_selected,
                comparisons=comparisons,paired={name:holdout(fresh[selected],reference36,name)
                                                for name in ("later","seed3","all")},
                exact_traces=exact,bonus_traces=bonus,stage_rounds={s:{k:sorted(vv) for k,vv in v.items()} for s,v in stages.items()},
                audited_rows=rows,raw_complete=raw,short_complete=short,scorer_sha256=digest(HERE/"score_regular.py"),
                frozen_sha256=manifest["frozen_sha256"])
    with (HERE/"results.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,separators=(",",":"))
        f.write("\n")
    render(result)


def render(result):
    plan=json.loads((HERE/"plan.json").read_bytes())
    h=["""<!doctype html><html lang="ko"><meta charset="utf-8"><title>연금복권 7등 이상·1등 800개 실험</title>
<style>
body{font:16px system-ui,sans-serif;background:#f5f8f6;color:#21372f;max-width:1240px;margin:32px auto;padding:0 20px}h2{margin-top:3rem}p{line-height:1.55}table{border-collapse:collapse;background:#fff;width:100%}td,th{text-align:left;border-bottom:1px solid #d9e2de;padding:8px}th{background:#e5efe9}a{color:#125e43}
</style><h1>연금복권 7등 이상·1등 800개 실험</h1>
<p>157~341회 · 세 시드 · 회차마다 첫 5개 발급을 같은 수로 대조. 판매권의 조별 장수를 중복 계산하지 않습니다.</p>
<p>일반 7등 이상은 끝 한 자리 이상 연속 일치입니다. 일반 여섯 자리 추천이 1등이 되려면 당첨 조가 필요하며, 보너스는 별도로 셉니다.</p>"""]
    def row(values,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in values)+"</tr>"
    def table(headers):
        return "<table><thead>"+row(headers,"th")+"</thead><tbody>"
    close="</tbody></table>"
    h.extend(["<h2>첫 5개 기준 비교</h2>",table(["방식","비교 구간","7등 이상 평균","한 개 이상 나온 조건","6등 이상","5등 이상","일반 여섯 자리","보너스"])])
    for label,mode in result["comparisons"].items():
        for block,title in (("all","전체"),("later","280~341회 · 시드 1·2"),("seed3","157~341회 · 시드 3")):
            g=mode["5"][block]
            h.append(row([label,title,f"{g['regular_mean']:.3f}",f"{g['any']}/{g['conditions']} ({g['any_rate']:.1%})",
                          g["sixth"],g["fifth"],g["exact"],g["bonus"]]))
    h.extend([close,"<h2>최종 발급 여섯 자리 일치</h2>",
              table(["구분","케이스","회차","시드·유형","번호","원본 순번","압축 순번","발급 순번"])])
    for field,label in (("exact_traces","일반"),("bonus_traces","보너스")):
        for e in result[field]:
            n=f"{e['group']}조 {e['number']}" if field=="exact_traces" else e["number"]
            h.append(row([label,e["case"],e["round"],e["context"],n,e["raw_position"],e["short_position"],e["issue_position"]]))
    h.extend([close,"<h2>800개 전체</h2><p>모든 발급 예산과 분리한 평가 구간은 <a href='results.json'>채점 상세</a>에 있습니다.</p>",
              table(["케이스","원본","압축","발급","첫 5개 7등 이상 평균","첫 5개 일반 여섯 자리","첫 10개 7등 이상 평균"])])
    for case,mode in result["cases"].items():
        i=case-1
        h.append(row([case,plan["raw"][i//80],plan["short"][i%80//8],plan["pick"][i%8],
                      f"{mode['5']['all']['regular_mean']:.3f}",mode["5"]["all"]["exact"],f"{mode['10']['all']['regular_mean']:.3f}"]))
    h.append(close)
    with (HERE/"comparison.html").open("x") as f:
        f.write("\n".join(h))


if __name__=="__main__":
    run()
