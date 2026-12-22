"""Buy-free replay of 2,000 fixed 12,000-game pools and their final 10 selections."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist, mean, stdev
from uuid import uuid4
import gzip
import hashlib
import json
import runpy
import subprocess
import tempfile
import traceback
import zipfile

ROOT=Path(__file__).resolve().parent
PREV=ROOT.parent/"1001-1250-prequential-1000-20261203"
REF=PREV/"run-20261203T113556Z-d3874b43"
prior=runpy.run_path(str(PREV/"replay.py"))
base,engine,salts,sha,save,start,send,mask,stats=(prior[k] for k in
    ("base","engine","salts","sha","save","start","send","mask","stats"))
parent_names=("기존 405번","기존 230번","기존 880번","현재 앱 방식")
retain_rules=("무작위","여러 원본에서 공통인 조합","장기 적중이 고른 조합","과거 적중과 핵심 번호 분포","최근 급등보다 장기 이력을 우선")
retain_rates=(65,80,90,96,99)
donor_bank=("균등","405·230번 조합에서 번호 1~2개 교체","과거 당첨과 기존 원본을 세 번호씩 결합",
            "기존 여러 원본에서 보충","핵심 12개·15개 조합을 혼합")
plans=("무작위 우선과 무작위 최종 10","과거 적중 우선과 최대 겹침 최소화",
       "여러 원본의 공통 조합과 반복 번호쌍 최소화","여러 기간 적중과 반복 세 번호 조합 최소화")
cases=[(src,r,p,b,method) for src in parent_names for r in retain_rules for p in retain_rates
       for b in donor_bank for method in plans]
ref_paths=(REF,prior["REF"],prior["app_archive"])


def grade_final(tickets, winning):
    main, bonus=mask(winning[:6]),mask(winning[6:])
    counts=[0]*6
    for ticket in tickets:
        matches=(ticket&main).bit_count()
        rank=(2 if ticket&bonus else 3) if matches==5 else {6:1,4:4,3:5}.get(matches,0)
        counts[rank]+=1
    return counts


def run_seed(rep,binary,out,refs):
    audited=set()
    path=out/f"seed-{rep}.jsonl.gz"
    with ExitStack() as stack:
        process=start(stack,[binary])
        archives=[stack.enter_context((p/f"seed-{rep}.jsonl").open()) for p in ref_paths]
        log=stack.enter_context(gzip.open(path,"xt",compresslevel=3))
        for ref,last_line,merge_line,app_line in zip(refs,*archives,strict=True):
            draw=ref["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(process," ".join(map(str,(draw,rep,seed,*ref["panels"],*ref["past"])))+"\n")
            assert process.stdout.readline().split()==["READY",str(draw),str(rep)]
            last,merged,app=map(json.loads,(last_line,merge_line,app_line))
            assert all(row["draw"]==draw and row["rep"]==rep and row["historyThrough"]==draw-1
                       for row in (last,merged,app))
            expected=[merged["orderedPoolHashes"][404],last["orderedPoolHashes"][229],last["orderedPoolHashes"][879],
                     app["sources"]["hedge"]["cases"]["40_fair"]["hash"]]
            found=[process.stdout.readline().strip() for _ in expected]
            assert found==expected, (draw,rep,[name for name,x,y in zip(parent_names,found,expected) if x!=y])
            control_hashes=[process.stdout.readline().strip() for _ in range(16)]
            case_hashes=[process.stdout.readline().split() for _ in cases]
            assert all(len(x)==64 for x in control_hashes)
            assert len(set(x[0] for x in case_hashes))==2000 and all(len(x)==2 and all(len(h)==64 for h in x) for x in case_hashes)
            digest=hashlib.sha256("".join([*found,*control_hashes,*(h for pair in case_hashes for h in pair)]).encode()).hexdigest()
            winning=ref["winning"]
            send(process,f"{draw} {mask(winning[:6])} {mask(winning[6:])}\n")
            baseline=[base["line"](process,6) for _ in parent_names]
            assert baseline==[last["references"][3],last["counts"][229],last["counts"][879],last["references"][0]]
            controls=[base["line"](process,6) for _ in range(16)]
            assert all(sum(v)==10 for v in controls)
            results=[]
            witnesses=[]
            for i,(h1,h2) in enumerate(case_hashes):
                raw=base["line"](process,6)
                final=base["line"](process,6)
                assert sum(raw)==12000 and sum(final)==10 and all(0<=f<=r for r,f in zip(raw,final)) and raw[1]<=1
                audit=i%3==rep and (37*i+17+rep*23)%250==draw-1001
                if audit or sum(final[1:4])>0:
                    tickets=base["line"](process,10)
                    assert len(set(tickets))==10 and all(m.bit_count()==6 and m.bit_length()<=45 for m in tickets)
                    assert base["pool_hash"](tickets)==h2 and grade_final(tickets,winning)==final
                    if sum(final[1:4])>0:
                        witnesses.append([i+1, tickets])
                if audit:
                    pool=base["line"](process,12000)
                    unique=set(pool)
                    assert len(unique)==12000 and all(m.bit_count()==6 and m.bit_length()<=45 for m in unique)
                    assert all(m in unique for m in tickets)
                    assert base["pool_hash"](pool)==h1 and engine["grade"](pool,winning)==raw
                    audited.add(i)
                results.append(raw[1:]+final[1:])
            log.write(json.dumps(dict(draw=draw,historyThrough=draw-1,rep=rep,baseline=baseline,controls=controls,
                counts=results,finalTopThreeWitnesses=witnesses,commitment=digest),separators=(",",":"))+"\n")
            if rep==0 and draw%25==0:
                log.flush()
                print(f"기준 시드 {draw}회차까지 원본·최종 10게임 채점 완료",flush=True)
        process.stdin.close()
        assert process.wait()==0 and len(audited)==sum(i%3==rep for i in range(len(cases)))
    return path


class Totals:
    def __init__(self):
        self.by_rank=[0]*5
        self.draw_count=[0]*5
        self.rounds_with_any=[0]*3
        self.by_seed=[0]*3
        self.exact_400plus=[0]*3
        self.joint=0

    def update(self,draw):
        for r in range(5):
            counts=[d[r] for d in draw]
            self.by_rank[r]+=sum(counts)
            self.draw_count[r]+=any(counts)
        for i,grades in enumerate(draw):
            win=sum(grades)
            self.by_seed[i]+=win
            self.rounds_with_any[i]+=win>0
            self.exact_400plus[i]+=grades[4]>=400
            self.joint+=bool(grades[0]) and 400<=grades[4]<=500

    def json(self):
        return dict(rankCounts=self.by_rank,distinctDrawsByRank=self.draw_count,
                    meanWin=sum(self.by_seed)/750,meanWinBySeed=[v/250 for v in self.by_seed],
                    roundsWithAnyBySeed=self.rounds_with_any,bestRank=next((i+1 for i,v in enumerate(self.by_rank) if v),None),
                    exactFifth400plusBySeed=self.exact_400plus,jointFirstAndFifth400to500=self.joint)


def interval(d,critical):
    difference=mean(d)
    scale=stdev(d)/250**.5
    return dict(difference=difference,estimate95=[difference-1.96*scale,difference+1.96*scale],
        estimateBonferroni2000=[difference-critical*scale,difference+critical*scale],
        first125=mean(d[:125]),last125=mean(d[125:]))


def summarize(logs):
    source_totals=[Totals() for _ in parent_names]
    final_controls=[Totals() for _ in range(16)]
    raw=[Totals() for _ in cases]
    final=[Totals() for _ in cases]
    raw_first_retained=[0]*len(cases)
    raw_405_retained=[0]*len(cases)
    when_raw_first=[[0]*5 for _ in cases]
    differences=[[[],[]] for _ in cases]
    winning_examples={}
    with ExitStack() as stack:
        streams=[stack.enter_context(gzip.open(p,"rt")) for p in logs]
        last_draw=1000
        for t,lines in enumerate(zip(*streams,strict=True),1001):
            last_draw=t
            group=[json.loads(line) for line in lines]
            assert [r["rep"] for r in group]==[0,1,2] and all(r["draw"]==t and r["historyThrough"]==t-1 for r in group)
            baselines=[[r["baseline"][idx][1:] for r in group] for idx in range(4)]
            for metric,series in zip(source_totals,baselines,strict=True):
                metric.update(series)
            for i,metric in enumerate(final_controls):
                metric.update([r["controls"][i][1:] for r in group])
            app_mean=mean(sum(v) for v in baselines[3])
            mean405=mean(sum(v) for v in baselines[0])
            for i,game_rows in enumerate(zip(*(r["counts"] for r in group),strict=True)):
                rs=[g[:5] for g in game_rows]
                fs=[g[5:] for g in game_rows]
                raw[i].update(rs)
                final[i].update(fs)
                raw_mean=mean(sum(v) for v in rs)
                differences[i][0].append(raw_mean-app_mean)
                differences[i][1].append(raw_mean-mean405)
                own=baselines[i//500]
                raw_first_retained[i]+=sum(r[0]*b[0] for r,b in zip(rs,own,strict=True))
                raw_405_retained[i]+=sum(r[0]*b[0] for r,b in zip(rs,baselines[0],strict=True))
                for r,f in zip(rs,fs,strict=True):
                    if r[0]:
                        for j,v in enumerate(f):
                            when_raw_first[i][j]+=v
            for seed,row in enumerate(group):
                for i,tickets in row["finalTopThreeWitnesses"]:
                    current=row["counts"][i-1]
                    winning_examples.setdefault(i,[]).append(dict(draw=t,seed=seed,rawGrades=current[:5],
                        finalGrades=current[5:],finalGames=[[
                            n for n in range(1,46) if mask_value>>(n-1)&1] for mask_value in tickets]))
        assert last_draw==1250
    critical=NormalDist().inv_cdf(1-.05/(2*len(cases)))
    records=[]
    for i,(source,keep,pct,bank,plan) in enumerate(cases):
        records.append(dict(id=i+1,source=source,retention=keep,retainedPct=pct,donorBank=bank,
            generationAndSelection=plan,raw=raw[i].json(),finalTen=final[i].json(),keptOwnFirst=raw_first_retained[i],
            kept405First=raw_405_retained[i],finalGradesWhenRawContainsFirst=when_raw_first[i],
            rawMeanVsApp=interval(differences[i][0],critical),rawMeanVs405=interval(differences[i][1],critical),
            finalTopThreeWitnesses=winning_examples.get(i+1,[])))
    return dict(references={name:dict(raw=source_totals[i].json(),
        finalTen={plans[j]:final_controls[i*4+j].json() for j in range(4)}) for i,name in enumerate(parent_names)},cases=records)


def report(out,s):
    def grade(rank):
        return f"{rank}등" if rank else "미당첨"
    def row(x):
        r,f=x["raw"],x["finalTen"]
        return (f'{x["id"]:04d} | {x["source"]} | {x["retention"]} {x["retainedPct"]}% | {x["donorBank"]} | '
                f'{x["generationAndSelection"]} | 원본 1등 {r["rankCounts"][0]}건 | 5등 이상 평균 {r["meanWin"]:.3f}게임 | '
                f'최종 최고 {grade(f["bestRank"])} | 최종 1~5등 {f["rankCounts"]} | 405번 원본 1등 보존 {x["kept405First"]}건')
    def final_key(x):
        return (-(x["finalTen"]["bestRank"] or 6),*x["finalTen"]["rankCounts"],x["raw"]["meanWin"])
    lines=["로또 2,000개 케이스 원본 및 최종 10게임",
        "1001~1250회. 각 회차 직전까지의 당첨 이력을 사용하고 기준 일정의 세 시드를 적용.",
        "원본에는 12,000개, 추첨 전에 고른 최종 묶음에는 10개의 서로 다른 조합이 들어감.",
        "원본 평균은 각 회차의 세 시드에 나온 1~5등 게임 수를 평균하고 회차 250개를 동일 가중.",
        "시드별 1등과 최종 등수 개수는 1~5등 순, 독립 추첨 표본 수는 250회.",
        "최종 10게임은 실험에서 정한 네 가지 선택법으로 만든 모의 추천.","","비교 기준"]
    for name,v in s["references"].items():
        raw=v["raw"]
        lines.append(f'{name} | 원본 1등 {raw["rankCounts"][0]}건 | 5등 이상 평균 {raw["meanWin"]:.3f}게임')
        for method,f in v["finalTen"].items():
            lines.append(f'  {method} | 최고 {grade(f["bestRank"])} | 최종 1~5등 {f["rankCounts"]}')
    for title,predicate,key in (
        ("최종 10게임 최고 등수",lambda x:True,final_key),
        ("최종 10게임 5등 이상 평균 최다",lambda x:True,lambda x:(x["finalTen"]["meanWin"],final_key(x))),
        ("원본 1등 최다",lambda x:True,lambda x:(x["raw"]["rankCounts"][0],x["raw"]["meanWin"])),
        ("원본 회차당 5등 이상 평균 최다",lambda x:True,lambda x:(x["raw"]["meanWin"],x["raw"]["rankCounts"][0])),
        ("405번 원본 1등을 모두 보존한 방식 중 원본 평균 최다",lambda x:x["kept405First"]==8,
         lambda x:(x["raw"]["meanWin"],final_key(x)))):
        lines.extend(["",title,*map(row,sorted(filter(predicate,s["cases"]),key=key,reverse=True)[:8])])
    lines.extend(["","전체 2,000개 케이스",*map(row,s["cases"])])
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    references={}
    for p in ref_paths:
        summary=json.loads((p/"summary.json").read_text())
        assert summary["status"]=="complete" and [sha(p/f"seed-{i}.jsonl") for i in range(3)]==summary["seedLogHashes"]
        references[p.name]=sha(p/"summary.json")
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    refs,manifest=prior["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for ref in refs:
        t=ref["draw"]
        ref["past"]=draws[t-313:t-1][::-1]
        assert len(ref["past"])==312 and ref["past"][:52][::-1]==ref["recent"]
    with zipfile.ZipFile(REF/"source.zip") as archive:
        for n in ("sources.hpp","bands.hpp","second_driver.cpp","third_driver.cpp","fourth_driver.cpp","fifth_driver.cpp","merge_driver.cpp"):
            (tmp/n).write_bytes(archive.read(n))
        driver=archive.read("driver.cpp").decode()
        assert driver.count("int main() {")==1
        (tmp/"prequential_driver.cpp").write_text(driver.replace("int main() {","int prequential_driver_main() {"))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for file in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(file,file.name)
    save(out/"plan.json",dict(draws=[1001,1250],cutoff="T-1",seeds=salts,referenceSummaryHashes=references,
        inputSha256=manifest["inputSha256"],sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),
        purpose="Track raw first and average grades 1–5, plus the actual grade of each forward-only descriptive final ten.",
        design="4 roots × 5 retain criteria × 5 retain rates × 5 donor banks × 4 donor/final strategies. All 2,000 raw sets differ by membership for every draw and seed. The final selections are immutable before grading.",
        finalTen="Top 64 by a method's fixed number score or seeded draw, then pick 10 with one of uniform, maximum overlap, pair or triple reuse ranking. Same four methods are run on unchanged source pools as reference.",
        evidence="Ordered SHA-256 of every raw and final pool is aggregated to one per-draw/seed commitment before passing winning numbers. Independently regrade one fully materialized raw/final pool per policy and each new final top-three hit.",
        cases=[dict(id=i+1,source=s,retention=r,retainedPct=p,donorBank=b,generationAndSelection=m)
               for i,(s,r,p,b,m) in enumerate(cases)]))
    with ProcessPoolExecutor(max_workers=3) as workers:
        tasks=[workers.submit(run_seed,rep,binary,out,refs) for rep in range(3)]
        logs=[future.result() for future in tasks]
    result=summarize(logs)
    previous=json.loads((REF/"summary.json").read_text())
    for name,x in zip(parent_names,(previous["references"]["기존 405번"],previous["cases"][229],previous["cases"][879],
                                    previous["references"]["현재 앱 방식"]),strict=True):
        actual=result["references"][name]["raw"]
        assert actual["rankCounts"][0]==x["first"] and abs(actual["meanWin"]-x["meanWin"])<1e-9
    result.update(status="complete",rawCases=2000,distinctDraws=250,seedCount=3,independentlyCheckedFullPools=2000,
        uniqueUnorderedPoolsPerRoundSeed=2000,rawTicketsGraded=18000000000,finalTicketsGraded=15000000,
        seedLogHashes=[sha(p) for p in logs])
    save(out/"summary.json",result)
    report(out,result)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-2000-final-") as tmp:
        try:
            run(out,Path(tmp))
        except BaseException:
            save(out/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
