"""Compare 200 raw lotto pools with two archives, without passing the result into generation."""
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

ROOT = Path(__file__).resolve().parent
PREV = ROOT.parent / "1001-1250-second-fifth-20261202"
REF = PREV / "run-20261202T131737Z-c3e0b54d"
prev = runpy.run_path(str(PREV/"replay.py"))
base,engine,salts,sha,save,start,send,mask,stats = (prev[k] for k in
    ("base","engine","salts","sha","save","start","send","mask","stats"))
retention = ("무작위 유지","초기 원본 조합 우선","312회 핵심 포함 우선","원본 안에서 드문 세 번호 우선")
rates = (30,45,60,75,85)
donors = ("기존 핵심 15개", "핵심 12개", "핵심 18개", "핵심 21개", "핵심 24개",
          "기존 핵심·312회 60:40", "기존 핵심·312회 80:20 및 400개 우선",
          "기존 핵심·52회 60:40 및 200개 미만 억제", "기존·52회·312회 60:20:20 및 1등 동시 조건",
          "기존·312회·확장 핵심 60:20:20 및 400개·하한 우선")
cases = [(r,k,d) for r in retention for k in rates for d in donors]


def inputs():
    refs,manifest=prev["get_inputs"]()
    for r in refs:
        old=r["focusMask"]
        hist=r["history"]
        weights=[2*sum(m>>b&1 for m in hist[-52:])+sum(m>>b&1 for m in hist[:-52]) for b in range(45)]
        ordered=sorted(range(45),key=lambda b:(not bool(old>>b&1),-weights[b],b))
        r["panels"]=[old,*[prev["as_mask"](ordered[:n]) for n in (12,18,21,24)],r["focuses"][1],r["focuses"][2]]
        assert len(set(r["panels"]))==7
    return refs,manifest


def run_seed(rep,binary,out,refs):
    audited=set()
    filename=out/f"seed-{rep}.jsonl"
    historical=prev["REFERENCE"]/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc=start(stack,[binary])
        older=stack.enter_context(historical.open())
        old=stack.enter_context((REF/f"seed-{rep}.jsonl").open())
        log=stack.enter_context(filename.open("x"))
        for r, older_line, old_line in zip(refs,older,old,strict=True):
            t=r["draw"]
            seed=(0x541936faa08b+t*1000003)^salts[rep]
            send(proc," ".join(map(str,(t,rep,seed,*r["panels"],*r["recent"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(t),str(rep)]
            old_row=json.loads(old_line)
            older_row=json.loads(older_line)["sources"]["hedge"]
            ref51=old_row["cases"][50]
            assert old_row["draw"]==t and old_row["historyThrough"]==t-1 and old_row["rep"]==rep
            assert [proc.stdout.readline().strip() for _ in range(3)]==[
                older_row["parentHash"],older_row["cases"]["40_fair"]["hash"],ref51["hash"]]
            frozen=[proc.stdout.readline().split() for _ in cases]
            assert all(len(line)==11 and len(line[0])==64 for line in frozen)
            assert len({line[0] for line in frozen})==200
            main,bonus=mask(r["winning"][:6]),mask(r["winning"][6:])
            send(proc,f"{t} {main} {bonus}\n")
            references=[base["line"](proc,6) for _ in range(3)]
            assert references==[old_row["original"],old_row["baseline"],ref51["counts"]]
            observed=[]
            for i,entry in enumerate(frozen):
                h,overlap,*mix=entry
                grades=base["line"](proc,6)
                keep=cases[i][1]*120
                groups=[tuple(map(int,mix[j:j+3])) for j in range(0,9,3)]
                assert sum(grades)==12000 and grades[1]<=1 and keep<=int(overlap)<=12000
                assert sum(n for _,_,n in groups)==12000-keep
                if (37*i+17+rep*23)%250==t-1001:
                    pool=base["line"](proc,12000)
                    assert len(set(pool))==12000 and all(m.bit_count()==6 and m.bit_length()<=45 for m in pool)
                    assert base["pool_hash"](pool)==h and engine["grade"](pool,r["winning"])==grades
                    offset=keep
                    for p,k,n in groups:
                        assert all((m&r["panels"][p]).bit_count()==k for m in pool[offset:offset+n])
                        offset+=n
                    audited.add(i)
                observed.append({"counts":grades,"overlap":int(overlap),"hash":h,"donors":groups})
            log.write(json.dumps({"draw":t,"historyThrough":t-1,"rep":rep,"panels":r["panels"],
                "baseline":references[1],"case51":references[2],"cases":observed},separators=(",",":"))+"\n")
            log.flush()
            if rep==0 and t%25==0:
                print(f"기준 시드 {t}회차 채점 완료",flush=True)
        proc.stdin.close()
        assert proc.wait()==0 and len(audited)==200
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
    baseline=counts(lambda r:r["baseline"])
    ref51=counts(lambda r:r["case51"])
    record=[]
    for i,(rule,keep,donor) in enumerate(cases):
        current=counts(lambda r:r["cases"][i]["counts"])
        m=metrics(current)
        goal=diff(current,baseline,400,500)
        above=diff(current,baseline,400,12000)
        hits=[]
        for s,games in enumerate(current):
            for t,v in enumerate(games):
                b,c=baseline[s][t],ref51[s][t]
                if b[1] or c[1] or v[1]:
                    hits.append(dict(draw=t+1001,seed=s,baselineFirst=b[1],case51First=c[1],first=v[1],
                        oldFifth=b[5],case51Fifth=c[5],fifth=v[5]))
        m.update(id=i+1,retention=rule,retainedPct=keep,donor=donor,bandGain=sum(goal),gain400plus=sum(above),
            bandGainVs51=sum(diff(current,ref51,400,500)),gain400plusVs51=sum(diff(current,ref51,400,12000)),
            bandGainFirst125=sum(goal[:125]),bandGainLast125=sum(goal[125:]),
            gain400plusFirst125=sum(above[:125]),gain400plusLast125=sum(above[125:]),
            pairedBand=stats["paired_band"](goal,200),paired400plus=stats["paired_band"](above,200),
            keptBaseline=sum(h["first"]*h["baselineFirst"] for h in hits),
            keptCase51=sum(h["first"]*h["case51First"] for h in hits),
            newFirst=sum(h["first"] and not h["baselineFirst"] for h in hits),events=hits)
        # The comparison budget is 200. Expose the adjustment under its actual size.
        for key in ("pairedBand","paired400plus"):
            m[key]["bonferroni200"]=m[key].pop("bonferroni100")
        record.append(m)
    return {"baseline":metrics(baseline),"case51":metrics(ref51),"cases":record}


def report(out,s):
    def line(x):
        return (f'{x["id"]:03d} | {x["retention"]} {x["retainedPct"]}% | {x["donor"]} | '
                f'400~500 {x["fifth400to500"]} | 400 이상 {x["fifth400plus"]} | 200 미만 {x["below200"]} | '
                f'1등 {x["jackpot"]} | 앱 원본 1등 보존 {x["keptBaseline"]} | 51번 1등 보존 {x["keptCase51"]} | '
                f'동시 400~500 {x["jointBand"]} | 동시 400 이상 {x["joint400plus"]} | '
                f'2등 {x["second"]} | 3등 {x["third"]}')
    labels=("목표 구간 최다","400개 이상 최다","앱 원본 1등 보존 후 400개 이상 최다",
            "1등 최다","같은 원본에서 1등과 5등 400~500개 최다")
    priorities=(lambda m:(sum(m["fifth400to500"]),m["keptBaseline"]),
        lambda m:(sum(m["fifth400plus"]),m["keptBaseline"]),
        lambda m:(m["keptBaseline"],sum(m["fifth400plus"]),sum(m["fifth400to500"])),
        lambda m:(sum(m["jackpot"]),m["keptBaseline"],sum(m["fifth400plus"])),
        lambda m:(sum(m["jointBand"]),m["keptBaseline"]))
    header=["로또 원본 12,000개 · 새 200개 케이스",
        "1001~1250회. 매 회차 직전까지만 사용. 대괄호 안 숫자는 같은 250회에서 기준·추가 A·추가 B 시드의 결과.",
        "각 게임의 본번호가 정확히 3개 일치한 건을 5등으로 셈. 반복 실험에 사용한 과거 회차로 최종 10게임은 채점하지 않음.",
        "동시 결과는 1등과 해당 수의 5등이 같은 회차·같은 시드 한 원본에 함께 나온 건수.","",
        "기존 앱 원본 기준",str(s["baseline"]),"직전 실험 51번 기준",str(s["case51"]),""]
    for name,key in zip(labels,priorities,strict=True):
        header.extend([name,*map(line,sorted(s["cases"],key=key,reverse=True)[:3]),""])
    (out/"결과.txt").write_text("\n".join(header+["전체 200개 케이스",*map(line,s["cases"])])+"\n",encoding="utf-8")


def run(out,tmp):
    ref_summary=json.loads((REF/"summary.json").read_text())
    ref_plan=json.loads((REF/"plan.json").read_text())
    assert ref_summary["status"]=="complete" and sha(REF/"source.zip")==ref_plan["sourceSha256"]
    assert [sha(REF/f"seed-{s}.jsonl") for s in range(3)]==ref_summary["seedLogHashes"]
    originals=json.loads((prev["REFERENCE"]/"summary.json").read_text())
    assert [sha(prev["REFERENCE"]/f"seed-{s}.jsonl") for s in range(3)]==originals["seedLogHashes"]
    refs,manifest=inputs()
    with zipfile.ZipFile(REF/"source.zip") as z:
        for n in ("sources.hpp","bands.hpp","driver.cpp"):
            (tmp/("second_driver.cpp" if n=="driver.cpp" else n)).write_bytes(z.read(n))
    exe=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(exe)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as zip_file:
        for p in (ROOT/"driver.cpp",ROOT/"replay.py",tmp/"second_driver.cpp",tmp/"sources.hpp",tmp/"bands.hpp"):
            zip_file.write(p,p.name)
    save(out/"plan.json",{"purpose":"200 genuine new replacement pools using four retention orders, five rates and ten donor structures",
        "draws":[1001,1250],"cutoff":"T-1 inclusive","seedSalts":salts,
        "references":["currently deployed policy replayed in original C++ research RNG","previous case 51, most historical first prizes"],
        "probes":"168 hypothetical draws, 24 in each old-focus stratum weighted by combinatorial share, plus 32 from reference pool at uniform weights for conditional metrics",
        "candidate fitting":"exact existing retained matches on probes plus theoretical donor match counts, before target outcome",
        "ranking":"400..500 primary, >=400, existing jackpot retention and joint, <200 and all ranks reported separately",
        "comparisons":"200 paired draw-level exploratory tests per 5th metric against app baseline; temporal half results descriptive",
        "cases":[dict(id=i+1,retention=r,retainedPct=k,donor=d) for i,(r,k,d) in enumerate(cases)],
        "inputSha256":manifest["inputSha256"],"referenceSha256":sha(REF/"summary.json"),"referenceLogs":ref_summary["seedLogHashes"],
        "sourceSha256":sha(out/"source.zip"),"binarySha256":sha(exe)})
    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs=[workers.submit(run_seed,s,exe,out,refs) for s in range(3)]
        logs=[e.result() for e in jobs]
    with ExitStack() as stack:
        handles=[stack.enter_context(p.open()) for p in logs]
        rows=[[json.loads(line) for line in rr] for rr in zip(*handles,strict=True)]
    assert len(rows)==250 and all([r["draw"] for r in g]==[i]*3 for i,g in enumerate(rows,1001))
    summary=analyze(rows)
    for k in ("fifth400to500","fifth400plus","below200","jackpot","jointBand"):
        assert ref_summary["baseline"][k]==summary["baseline"][k]
        assert ref_summary["cases"][50][k]==summary["case51"][k]
    summary.update(status="complete",rawCases=200,seedCount=3,distinctDraws=250,independentlyCheckedFullPools=600,
        uniquePoolsPerRoundSeed=200,variantTicketsGraded=1800000000,seedLogHashes=[sha(p) for p in logs])
    save(out/"summary.json",summary)
    report(out,summary)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-third-") as temp:
        try:
            run(out,Path(temp))
        except BaseException as error:
            save(out/"failure.json",{"status":"incomplete","error":repr(error)})
            raise
