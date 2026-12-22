"""Backtest 400 new raw portfolios branching from the app and the saved case 52."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import runpy
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent
THIRD=ROOT.parent/"1001-1250-third-fifth-20261202"
REF=THIRD/"run-20261202T132458Z-003d1f3b"
prior=runpy.run_path(str(THIRD/"replay.py"))
base,engine,salts,sha,save,start,send,mask,stats=(prior[k] for k in ("base","engine","salts","sha","save","start","send","mask","stats"))
APPLY="현재 앱 원본"
WATCH="이전 52번 원본"
retention=("무작위 유지","양쪽 원본에 공통인 조합 우선","원본에서 반복이 드문 세 번호 우선","핵심 12개 개수가 덜 쓰인 조합 우선")
rates=(50,70,85,95,97)
methods=("균등 보충","반대 원본에서 보충","유지 조합에서 1개 교체","유지 조합에서 2개 교체",
    "최근 52회와 정확히 3개 공유","가상 1등 12개와 정확히 3개 공유",
    "균등과 가상 1등 주변을 반반 보충","핵심 12개 기준 목표 범위 보충",
    "핵심 12·15개 혼합","핵심 12·15개와 장기 핵심 혼합")
cases=[(root,r,k,m) for root in (APPLY,WATCH) for r in retention for k in rates for m in methods]


def run_seed(rep,binary,out,refs):
    audited=set()
    filename=out/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc=start(stack,[binary])
        source=stack.enter_context((REF/f"seed-{rep}.jsonl").open())
        app_source=stack.enter_context((prior["prev"]["REFERENCE"]/f"seed-{rep}.jsonl").open())
        log=stack.enter_context(filename.open("x"))
        for r,row,line in zip(refs,source,app_source,strict=True):
            t=r["draw"]
            seed=(0x541936faa08b+t*1000003)^salts[rep]
            send(proc," ".join(map(str,(t,rep,seed,*r["panels"],*r["recent"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(t),str(rep)]
            archived=json.loads(row)
            archive_app=json.loads(line)
            record52=archived["cases"][51]
            assert archived["draw"]==t and archived["historyThrough"]==t-1 and archived["rep"]==rep
            assert proc.stdout.readline().strip()==archive_app["sources"]["hedge"]["cases"]["40_fair"]["hash"]
            assert proc.stdout.readline().strip()==record52["hash"]
            hashes=[proc.stdout.readline().strip() for _ in cases]
            assert len(set(hashes))==400 and all(len(h)==64 for h in hashes)
            main,bonus=mask(r["winning"][:6]),mask(r["winning"][6:])
            send(proc,f"{t} {main} {bonus}\n")
            baseline=base["line"](proc,6)
            watched=base["line"](proc,6)
            assert baseline==archived["baseline"] and watched==record52["counts"]
            counts=[]
            for i,h in enumerate(hashes):
                grades=base["line"](proc,6)
                assert sum(grades)==12000 and grades[1]<=1
                if (37*i+17+rep*23)%250==t-1001:
                    pool=base["line"](proc,12000)
                    assert len(set(pool))==12000 and all(m.bit_count()==6 and m.bit_length()<=45 for m in pool)
                    assert base["pool_hash"](pool)==h and engine["grade"](pool,r["winning"])==grades
                    audited.add(i)
                counts.append(grades)
            log.write(json.dumps({"draw":t,"historyThrough":t-1,"rep":rep,"baseline":baseline,
                "case52":watched,"counts":counts,"orderedPoolHashes":hashes},separators=(",",":"))+"\n")
            log.flush()
            if rep==0 and t%25==0:
                print(f"기준 시드 {t}회차 채점 완료",flush=True)
        proc.stdin.close()
        assert proc.wait()==0 and len(audited)==400
    return filename


def analyze(rows):
    def counts(get):
        return [[get(g[s]) for g in rows] for s in range(3)]
    def metrics(series):
        m=stats["metrics"]([[v[5] for v in s] for s in series],[[v[1] for v in s] for s in series])
        m["second"]=[sum(v[2] for v in s) for s in series]
        m["third"]=[sum(v[3] for v in s) for s in series]
        m["joint400plus"]=[sum(v[1] and v[5]>=400 for v in s) for s in series]
        return m
    def diff(a,b,low,high):
        return [sum((low<=a[s][t][5]<=high)-(low<=b[s][t][5]<=high) for s in range(3)) for t in range(250)]
    app=counts(lambda r:r["baseline"])
    prior52=counts(lambda r:r["case52"])
    records=[]
    for i,(source,rule,keep,donor) in enumerate(cases):
        current=counts(lambda r:r["counts"][i])
        parent=app if source==APPLY else prior52
        result=metrics(current)
        g_band=diff(current,parent,400,500)
        g_above=diff(current,parent,400,12000)
        hits=[]
        for s,games in enumerate(current):
            for t,v in enumerate(games):
                a,b=app[s][t],prior52[s][t]
                if a[1] or b[1] or v[1]:
                    hits.append(dict(draw=t+1001,seed=s,appFirst=a[1],prior52First=b[1],first=v[1],
                        appFifth=a[5],prior52Fifth=b[5],fifth=v[5]))
        result.update(id=i+1,source=source,retention=rule,retainedPct=keep,donor=donor,
            gainBandVsOwn=sum(g_band),gain400plusVsOwn=sum(g_above),
            gainBandVsApp=sum(diff(current,app,400,500)),gain400plusVsApp=sum(diff(current,app,400,12000)),
            gainBandVs52=sum(diff(current,prior52,400,500)),gain400plusVs52=sum(diff(current,prior52,400,12000)),
            gainBandFirst125=sum(g_band[:125]),gainBandLast125=sum(g_band[125:]),
            gain400plusFirst125=sum(g_above[:125]),gain400plusLast125=sum(g_above[125:]),
            pairedBand=stats["paired_band"](g_band,400),paired400plus=stats["paired_band"](g_above,400),
            keptApp=sum(h["first"]*h["appFirst"] for h in hits),
            kept52=sum(h["first"]*h["prior52First"] for h in hits),events=hits)
        for key in ("pairedBand","paired400plus"):
            result[key]["bonferroni400"]=result[key].pop("bonferroni100")
        records.append(result)
    return {"baseline":metrics(app),"case52":metrics(prior52),"cases":records}


def report(out,s):
    def line(m):
        return (f'{m["id"]:03d} | {m["source"]} | {m["retention"]} {m["retainedPct"]}% | {m["donor"]} | '
                f'400~500 {m["fifth400to500"]} | 400 이상 {m["fifth400plus"]} | 200 미만 {m["below200"]} | '
                f'1등 {m["jackpot"]} | 앱 1등 보존 {m["keptApp"]} | 52번 1등 보존 {m["kept52"]} | '
                f'동시 400~500 {m["jointBand"]} | 동시 400 이상 {m["joint400plus"]} | '
                f'2등 {m["second"]} | 3등 {m["third"]}')
    header=["로또 원본 12,000개 · 새 400개 케이스",
        "1001~1250회에서 매회 직전까지만 사용. 대괄호는 같은 250회에서 기준·추가 A·추가 B 시드 성적.",
        "5등은 본번호가 정확히 3개 일치한 게임. 동시 성적은 1등과 해당 수의 5등이 같은 회차·같은 시드 원본에 들어간 경우.",
        "탐색에 이미 사용했던 회차이며 최종 추천 10게임은 평가 범위 밖.", "",
        "현재 앱 원본",str(s["baseline"]),"직전 200개 실험의 52번 원본",str(s["case52"]),""]
    for name,key in [
        ("1등과 5등 400~500개 동시 최다",lambda m:(sum(m["jointBand"]),m["kept52"],sum(m["jackpot"]))),
        ("1등 최다",lambda m:(sum(m["jackpot"]),sum(m["jointBand"]))),
        ("5등 400개 이상 최다",lambda m:(sum(m["fifth400plus"]),m["keptApp"])),
        ("5등 400~500개 최다",lambda m:(sum(m["fifth400to500"]),sum(m["jointBand"]))),
        ("52번의 1등 보존과 5등 400개 이상",lambda m:(m["kept52"],sum(m["fifth400plus"]),sum(m["jointBand"])))]:
        header.extend([name,*map(line,sorted(s["cases"],key=key,reverse=True)[:3]),""])
    (out/"결과.txt").write_text("\n".join(header+["전체 400개 케이스",*map(line,s["cases"])])+"\n",encoding="utf-8")


def run(out,tmp):
    reference=json.loads((REF/"summary.json").read_text())
    old_plan=json.loads((REF/"plan.json").read_text())
    assert reference["status"]=="complete" and sha(REF/"source.zip")==old_plan["sourceSha256"]
    assert [sha(REF/f"seed-{s}.jsonl") for s in range(3)]==reference["seedLogHashes"]
    assert [sha(prior["prev"]["REFERENCE"]/f"seed-{s}.jsonl") for s in range(3)]==old_plan["referenceLogs"] or (
           [sha(prior["prev"]["REFERENCE"]/f"seed-{s}.jsonl") for s in range(3)]==
           json.loads((prior["prev"]["REFERENCE"]/"summary.json").read_text())["seedLogHashes"])
    refs,manifest=prior["inputs"]()
    with zipfile.ZipFile(REF/"source.zip") as z:
        for n in ("sources.hpp","bands.hpp","second_driver.cpp"):
            (tmp/n).write_bytes(z.read(n))
        previous=z.read("driver.cpp").decode()
        assert previous.count("int main() {")==1
        (tmp/"third_driver.cpp").write_text(previous.replace("int main() {","int third_driver_main() {"))
    exe=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(exe)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for f in (ROOT/"driver.cpp",ROOT/"replay.py",*(tmp/n for n in ("third_driver.cpp","second_driver.cpp","sources.hpp","bands.hpp"))):
            z.write(f,f.name)
    save(out/"plan.json",{"draws":[1001,1250],"cutoff":"T-1 inclusive","seedSalts":salts,
        "cases":[dict(id=i+1,source=s,retention=r,retainedPct=k,donor=d) for i,(s,r,k,d) in enumerate(cases)],
        "references":"app and prior case 52 regenerated at their original seed, ordered pool hashes and official grading compared before analysis",
        "metrics":"400..500, at least 400, less than 200, second, third, first retention and joint first with fifth counts. Probe-based donors use theoretical match probabilities and only historical or generated data.",
        "paired":"per-draw exploratory comparisons with the variant's own parent, using three seed differences; 400 comparisons per metric",
        "referenceSha256":sha(REF/"summary.json"),"referenceLogs":reference["seedLogHashes"],
        "inputSha256":manifest["inputSha256"],"sourceSha256":sha(out/"source.zip"),"binarySha256":sha(exe)})
    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs=[workers.submit(run_seed,s,exe,out,refs) for s in range(3)]
        logs=[job.result() for job in jobs]
    with ExitStack() as stack:
        handles=[stack.enter_context(p.open()) for p in logs]
        rows=[[json.loads(line) for line in rr] for rr in zip(*handles,strict=True)]
    assert len(rows)==250 and all([r["draw"] for r in g]==[i]*3 for i,g in enumerate(rows,1001))
    summary=analyze(rows)
    for k in ("fifth400to500","fifth400plus","below200","jackpot","jointBand","joint400plus"):
        assert reference["baseline"][k]==summary["baseline"][k]
        assert reference["cases"][51][k]==summary["case52"][k]
    summary.update(status="complete",rawCases=400,seedCount=3,distinctDraws=250,independentlyCheckedFullPools=1200,
        uniquePoolsPerRoundSeed=400,variantTicketsGraded=3600000000,seedLogHashes=[sha(p) for p in logs])
    save(out/"summary.json",summary)
    report(out,summary)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-fourth-") as temp:
        try:
            run(out,Path(temp))
        except BaseException as error:
            save(out/"failure.json",{"status":"incomplete","error":repr(error)})
            raise
