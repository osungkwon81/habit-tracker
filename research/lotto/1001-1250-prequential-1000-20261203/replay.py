"""Evaluate 1,000 new historical 12,000-game pools under the previously used draw and seed schedule."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist, mean, median, stdev
from uuid import uuid4
from math import sqrt
import json
import runpy
import subprocess
import tempfile
import traceback
import zipfile

ROOT=Path(__file__).resolve().parent
MERGE=ROOT.parent/"1001-1250-merge-800-20261202"
REF=MERGE/"run-20261202T135219Z-f3740442"
old=runpy.run_path(str(MERGE/"replay.py"))
base,engine,salts,sha,save,start,send,mask,stats=(old[k] for k in ("base","engine","salts","sha","save","start","send","mask","stats"))
third=old["third"]
reference_paths=old["reference_paths"]
app_archive=reference_paths[3]
pool52_archive=reference_paths[1]
pool242_archive=reference_paths[2]
pool248_archive=reference_paths[4]
names=("현재 앱 방식","기존 242번","기존 248번","기존 405번","기존 749번","기존 52번")
parents=("기존 405번","기존 749번","기존 242번","현재 앱 방식")
retention=("무작위","여러 원본에 공통인 조합 우선","최근 52회의 5등 이상 적중 우선",
           "이전 312회 세 구간에 걸쳐 꾸준한 조합 우선","최근 52회 적중이 장기보다 증가한 조합 우선")
rates=(50,70,85,95,99)
banks=("균등","405·749번 조합에서 번호 1~3개 교체","과거 회차 한 개와 정확히 세 번호 공유",
       "두 과거 회차에서 세 번호씩 추출","기존 원본에서 가져오기")
order=("무작위","이전 312회에 실제 5등 이상이었던 조합 우선")
cases=[(parent,r,p,b,o) for parent in parents for r in retention for p in rates for b in banks for o in order]


def run_seed(rep,binary,out,refs):
    audited=set()
    outfile=out/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        process=start(stack,[binary])
        archives=[stack.enter_context((p/f"seed-{rep}.jsonl").open()) for p in
            (app_archive,pool52_archive,pool242_archive,pool248_archive,REF)]
        log=stack.enter_context(outfile.open("x"))
        for ref,*lines in zip(refs,*archives,strict=True):
            draw=ref["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(process," ".join(map(str,(draw,rep,seed,*ref["panels"],*ref["past"])))+"\n")
            assert process.stdout.readline().split()==["READY",str(draw),str(rep)]
            app,row52,row242,row248,merged=map(json.loads,lines)
            assert all(row["draw"]==draw and row["rep"]==rep and row["historyThrough"]==draw-1
                       for row in (app,row52,row242,row248,merged))
            expected_hashes=[app["sources"]["hedge"]["cases"]["40_fair"]["hash"],row242["orderedPoolHashes"][241],
                row248["orderedPoolHashes"][247],merged["orderedPoolHashes"][404],merged["orderedPoolHashes"][748],
                row52["cases"][51]["hash"]]
            observed=[process.stdout.readline().strip() for _ in names]
            assert observed==expected_hashes,(draw,rep,[key for key,a,b in zip(names,observed,expected_hashes) if a!=b])
            hashes=[process.stdout.readline().strip() for _ in cases]
            assert len(set(hashes))==1000 and all(len(h)==64 for h in hashes)
            winning=ref["winning"]
            send(process,f"{draw} {mask(winning[:6])} {mask(winning[6:])}\n")
            baseline=[base["line"](process,6) for _ in names]
            assert baseline==[merged["references"][0],merged["references"][2],merged["references"][4],
                              merged["counts"][404],merged["counts"][748],merged["references"][1]]
            outcomes=[]
            for i,h in enumerate(hashes):
                grade=base["line"](process,6)
                assert sum(grade)==12000 and grade[1]<=1
                if rep<2 and (37*i+17+rep*23)%250==draw-1001:
                    pool=base["line"](process,12000)
                    assert len(set(pool))==12000 and all(m.bit_count()==6 and m.bit_length()<=45 for m in pool)
                    assert base["pool_hash"](pool)==h and engine["grade"](pool,winning)==grade
                    audited.add(i)
                outcomes.append(grade)
            log.write(json.dumps(dict(draw=draw,historyThrough=draw-1,rep=rep,references=baseline,
                counts=outcomes,orderedPoolHashes=hashes),separators=(",",":"))+"\n")
            log.flush()
            if rep==0 and draw%25==0:
                print(f"기준 시드 {draw}회차 채점 완료",flush=True)
        process.stdin.close()
        assert process.wait()==0 and len(audited)==(1000 if rep<2 else 0)
    return outfile


def summarize(rows):
    def counts(f):
        return [[f(g[s]) for g in rows] for s in range(3)]
    references=[counts(lambda r:r["references"][i]) for i in range(len(names))]
    def paired_average(s):
        return [mean(sum(s[rep][d][1:]) for rep in range(3)) for d in range(250)]
    ref_days=list(map(paired_average,references))
    critical=NormalDist().inv_cdf(1-.05/(2*len(cases)))
    def interval(m,c):
        delta=[z-b for z,b in zip(m,c,strict=True)]
        center=mean(delta)
        scale=stdev(delta)/sqrt(len(delta))
        return dict(subtract=center,first125=mean(delta[:125]),last125=mean(delta[125:]),
                    approximate95Interval=[center-1.96*scale,center+1.96*scale],
                    approximateBonferroni1000Interval=[center-critical*scale,center+critical*scale])
    def metrics(s):
        return {
            "first":sum(v[1] for g in s for v in g),
            "second":sum(v[2] for g in s for v in g),
            "third":sum(v[3] for g in s for v in g),
            "firstDistinctDraws":sum(any(s[rep][d][1] for rep in range(3)) for d in range(250)),
            "meanWinBySeed":[mean(sum(v[1:]) for v in g) for g in s],
            "meanWin":mean(paired_average(s)),
            "medianWin":median(paired_average(s)),
            "exactFifth400to500":[sum(400<=v[5]<=500 for v in g) for g in s],
            "exactFifth400plus":[sum(v[5]>=400 for v in g) for g in s],
            "jointBand":sum(v[1] and 400<=v[5]<=500 for g in s for v in g),
        }
    plotted=[]
    for i,(source,keep,pct,bank,choice) in enumerate(cases):
        series=counts(lambda r:r["counts"][i])
        result=metrics(series)
        votes=paired_average(series)
        events=[]
        for seed,g in enumerate(series):
            for d,v in enumerate(g):
                app,ref405=references[0][seed][d],references[3][seed][d]
                own=references[names.index(source)][seed][d]
                if own[1] or ref405[1] or v[1]:
                    events.append(dict(draw=d+1001,seed=seed,first=v[1],first405=ref405[1],firstOwn=own[1],
                                  fifth=v[5],fifth405=ref405[5],avgMetric=sum(v[1:]),appFifth=app[5]))
        result.update(id=i+1,source=source,retention=keep,retainedPct=pct,bank=bank,selection=choice,
            events=events,kept405=sum(v["first"]*v["first405"] for v in events),
            keptOwn=sum(v["first"]*v["firstOwn"] for v in events),
            vsApp=interval(votes,ref_days[0]),vs405=interval(votes,ref_days[3]),
            vsOwn=interval(votes,ref_days[names.index(source)]))
        plotted.append(result)
    return dict(references=dict(zip(names,map(metrics,references))),cases=plotted)


def report(out,s):
    def result(x):
        return (f'1등 {x["first"]}건 ({x["firstDistinctDraws"]}회차) | '
            f'5등 이상 회차당 평균 {x["meanWin"]:.3f}게임 | 회차 중앙값 {x["medianWin"]:.1f}게임 | '
            f'동시 1등·5등 400~500게임 {x["jointBand"]}건 | 5등 400게임 이상 {x["exactFifth400plus"]}')
    def row(x):
        return (f'{x["id"]:04d} | {x["source"]} | {x["retention"]} {x["retainedPct"]}% | {x["bank"]} | '
                f'{x["selection"]} | {result(x)} | 405번 1등 보존 {x["kept405"]}')
    lines=["로또 원본 12,000게임 · 1,000개 새 케이스",
        "1001~1250회에서 직전 312회의 결과만 사용했다. 같은 250회를 기준·추가 A·추가 B 시드에 사용했다.",
        "각 회차의 1~5등 게임 수를 먼저 세 시드 평균으로 계산하고, 250개 회차의 평균을 냈다.",
        "1등과 동시 성적의 건수는 세 시드를 합산하고 같은 회차는 회차 수에서 한 번만 센다.",
        "비교는 이미 검토했던 과거 회차와 12,000게임 원본에 해당한다.","","비교 기준"]
    for name,value in s["references"].items():
        lines.append(f"{name} | {result(value)}")
    selectors=[
        ("1등 최다",lambda x:True,lambda x:(x["first"],x["meanWin"],x["jointBand"])),
        ("회차당 평균 5등 이상 최다",lambda x:True,lambda x:(x["meanWin"],x["first"],x["jointBand"])),
        ("기존 405번의 1등 8건 모두 보존한 케이스 중 평균 최다",lambda x:x["kept405"]==8,
         lambda x:(x["meanWin"],x["first"],x["jointBand"])),
        ("같은 원본에 1등과 5등 400~500게임 최다",lambda x:True,lambda x:(x["jointBand"],x["first"],x["meanWin"])),
    ]
    for title,predicate,key in selectors:
        lines.extend(["",title,*map(row,sorted(filter(predicate,s["cases"]),key=key,reverse=True)[:5])])
    lines.extend(["","전체 1,000개 케이스",*map(row,s["cases"])])
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    path_set=(app_archive,pool52_archive,pool242_archive,pool248_archive,REF)
    manifests={}
    for path in path_set:
        saved=json.loads((path/"summary.json").read_text())
        assert saved["status"]=="complete" and [sha(path/f"seed-{rep}.jsonl") for rep in range(3)]==saved["seedLogHashes"]
        manifests[path.name]=sha(path/"summary.json")
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    refs,manifest=third["inputs"]()
    all_draws=[mask(v[:6]) for v in engine["load_draws"]()]
    for r in refs:
        t=r["draw"]
        r["past"]=all_draws[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(REF/"source.zip") as archive:
        for name in ("sources.hpp","bands.hpp","second_driver.cpp","third_driver.cpp","fourth_driver.cpp","fifth_driver.cpp"):
            (tmp/name).write_bytes(archive.read(name))
        prior=archive.read("driver.cpp").decode()
        assert prior.count("int main() {")==1
        (tmp/"merge_driver.cpp").write_text(prior.replace("int main() {","int merge_driver_main() {"))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for p in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(p,p.name)
    save(out/"plan.json",dict(draws=[1001,1250],history="latest 312 main draws, T-1 cutoff",seeds=salts,
        metrics="rank 1 count, mean prize ranks 1 to 5 and joint jackpot/exact rank-5 band; paired mean intervals are exploratory",
        sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),inputSha256=manifest["inputSha256"],references=manifests,
        design="Four archived sources, five retain orders, five retain sizes, five donor proposal methods, two donor rankings. Count earlier 3+ matches by unioning triple bitsets across three disjoint windows. No outcome is passed to generation. Check 1000 distinct unordered pools for every draw and seed.",
        cases=[dict(id=i+1,source=s,retention=r,retainedPct=p,bank=b,selection=o) for i,(s,r,p,b,o) in enumerate(cases)]))
    with ProcessPoolExecutor(max_workers=3) as workers:
        futures=[workers.submit(run_seed,s,binary,out,refs) for s in range(3)]
        logs=[e.result() for e in futures]
    with ExitStack() as stack:
        streams=[stack.enter_context(p.open()) for p in logs]
        rows=[[json.loads(line) for line in g] for g in zip(*streams,strict=True)]
    assert len(rows)==250 and all([r["draw"] for r in g]==[i]*3 for i,g in enumerate(rows,1001))
    result=summarize(rows)
    old_mean=json.loads((REF/"fifth-or-higher.json").read_text())
    for key in ("현재 앱 방식","기존 242번","기존 248번","기존 52번"):
        assert abs(result["references"][key]["meanWin"]-old_mean["references"][key.replace("기존","이전")]["meanWin"])<1e-9
    for name,number in (("기존 405번",405),("기존 749번",749)):
        prior=old_mean["cases"][number-1]
        assert result["references"][name]["first"]==prior["first"] and abs(result["references"][name]["meanWin"]-prior["meanWin"])<1e-9
    result.update(status="complete",rawCases=1000,distinctDraws=250,seedCount=3,independentlyCheckedFullPools=2000,
        uniqueUnorderedPoolsPerRoundSeed=1000,variantTicketsGraded=9000000000,seedLogHashes=[sha(p) for p in logs])
    save(out/"summary.json",result)
    report(out,result)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-1000-") as temp:
        try:
            run(out,Path(temp))
        except BaseException:
            save(out/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
