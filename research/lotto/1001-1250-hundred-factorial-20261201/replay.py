"""Ten new selection rules crossed with ten source families; exact jackpot retention is primary."""
import json
import math
import os
import platform
import runpy
import subprocess
import tempfile
import traceback
import zipfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ROOT=Path(__file__).resolve().parent
THIRTY=ROOT.parent/"1001-1250-final-factorial-20261201"
REF=THIRTY/"run-20261201T135552Z-20e91e43"
base=runpy.run_path(str(THIRTY/"replay.py"))
sha,save,read,read_rows=(base[x] for x in ("sha","save","read","read_rows"))
original,engine,previous,salts=(base[x] for x in ("original","engine","previous","salts"))
sources={**base["sources"],
    "mix05":"핵심 번호 0개·5개를 9대1로 혼합","panel222":"세 구역에서 2개씩 추출",
    "neighbours":"과거 본번호 4개 유지·2개 교체","far39":"직전 39회 각각과 2개 이하 겹침"}
methods={"cover4":"네 번호 조합 포괄","entropy":"모의추첨을 구분하는 10게임","partition":"세 구역별 역할 배분",
         "bits":"과거 패턴 희소도 10분위","calendar":"시차별 반복 신호","jackknife":"한 구간을 빼도 유지되는 점수",
         "neighbourTime":"3회 흐름이 비슷한 과거 이웃","columns":"정렬 위치가 대조되는 다섯 쌍",
         "race":"10게임 묶음 단계별 선발","balance":"여러 크기의 번호 구간 균형"}
controls=("tournament","random")
added=tuple(sources)[6:]


def build(out,tmp):
    with zipfile.ZipFile(REF/"source.zip") as archive:
        for name in ("sources.hpp","tournament_archive.hpp"):
            (tmp/name).write_bytes(archive.read(name))
    subprocess.run(["clang++","-O3","-std=c++17","-I",tmp,ROOT/"driver.cpp","-o",tmp/"driver"],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        files=("driver.cpp","coverage.hpp","evidence.hpp","portfolios.hpp","additional.hpp","analyze.py","jackpot_audit.py","report.py","replay.py")
        for f in files: z.write(ROOT/f,f)
        for name in ("sources.hpp","tournament_archive.hpp"): z.write(tmp/name,name)


def calibration():
    # Analytical planning for one additional raw source, independent of any historical winners.
    def comb(n,k):
        return math.comb(n,k) if 0<=k<=n else 0
    def expected(h,k):
        numerator=sum(comb(k,x)*comb(15-k,h-x)*comb(6-k,3-x)*comb(24+k,6-h-3+x) for x in range(4))
        return 12000*numerator/(comb(15,h)*comb(30,6-h))
    return [0.90*expected(0,k)+0.10*expected(5,k) for k in range(7)]


def eval_seed(rep,exe,out,inputs):
    path=out/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc=original["bridge"]["start"](stack,[exe])
        prior=stack.enter_context((REF/f"seed-{rep}.jsonl").open())
        log=stack.enter_context(path.open("x"))
        for ref,prior_line in zip(inputs,prior,strict=True):
            draw=ref["draw"]
            assert ref["history"] and ref["top15"]
            gen_seed=ref["poolSeed"]^salts[rep]
            alg_seed=(0x541936faa08b+draw*1000003)^salts[rep]
            labels=original["trial"]["prior"]["trend"]["label_order"]([x-1 for x in ref["top15"]])
            pools={w:list(original["ordered_pool"](w,gen_seed,labels)) for w in ("2.50","3.50")}
            msg=f"{draw} {rep} {ref['focusMask']} {alg_seed}\n"+" ".join(map(str,ref["history"]))+"\n"
            for pool in pools.values(): msg+=" ".join(map(str,pool))+"\n"
            original["bridge"]["send"](proc,msg)
            if base["line"](proc,2)!=[draw,rep]:
                raise ValueError(f"mismatched selector reply at {draw}/{rep}")
            selected={}
            for s in sources:
                if s not in pools: pools[s]=base["line"](proc,12000)
                pool=pools[s]
                assert len(pool)==len(set(pool))==12000 and all(m>0 and m.bit_length()<=45 and m.bit_count()==6 for m in pool)
                if s=="mix05":
                    assert all((m&ref["focusMask"]).bit_count()==(5 if i%10==0 else 0) for i,m in enumerate(pool))
                selected[s]={}
                for method in (*methods,*controls):
                    ix=base["line"](proc,10)
                    assert len(set(ix))==10 and all(0<=i<len(pool) for i in ix)
                    selected[s][method]=[pool[i] for i in ix]
            # Outcomes and reference records are first accessed after all 100 choices are committed.
            original_row=json.loads(prior_line)
            assert original_row["draw"]==draw and original_row["through"]==draw-1 and original_row["rep"]==rep
            actual=ref["winning"]
            main,bonus=previous["mask"](actual[:6]),previous["mask"](actual[6:])
            row={}
            for s,batches in selected.items():
                pool=pools[s]
                raw_counts=engine["grade"](pool,actual)
                jackpot_slot=(pool.index(main)+1) if main in pool else None
                assert raw_counts[1]==int(jackpot_slot is not None)
                digest=base["pool_hash"](pool)
                picks={m:{"games":g,"grades":previous["base"]["previous"]["grade"](g,main,bonus)} for m,g in batches.items()}
                if s not in added:
                    recorded=original_row["sources"][s]
                    assert digest==recorded["poolHash"] and raw_counts==recorded["raw"]
                    for c in controls: assert picks[c]==recorded["choices"][c]
                row[s]={"raw":raw_counts,"poolHash":digest,"rawJackpotSlot":jackpot_slot,"choices":picks}
            log.write(json.dumps({"draw":draw,"through":draw-1,"rep":rep,"sources":row},separators=(",",":"))+"\n")
            log.flush()
            if draw%50==0:
                os.fsync(log.fileno())
                if rep==0: print(f"primary seed through {draw}",flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    return path


def run(out,tmp):
    from analyze import summarize
    from jackpot_audit import audit
    from report import write_report
    plan,prior_summary=read(REF/"plan.json"),read(REF/"summary.json")
    assert sha(REF/"source.zip")==plan["sourceZipHash"] and prior_summary["status"]=="complete"
    assert [sha(REF/f"seed-{r}.jsonl") for r in range(3)]==prior_summary["seedLogSHA256"]
    inputs,anchor=base["get_inputs"]()
    assert anchor["inputSha256"]==plan["archiveDrawsSha256"]
    build(out,tmp)
    save(out/"plan.json",{"scope":"100 new historical workflows, 1001..1250 previously examined, not independent final evaluation",
        "draws":[1001,1250],"sources":sources,"methods":methods,"preDrawHistory":"only 156 most recent main results through T-1; archived focus/pool metadata through T-1",
        "primary":"exactly six main numbers: raw pool contains jackpot and final ten retain it. Compare each source and seed with raw jackpot opportunities. No jackpot winner declared from lower prizes.",
        "secondary":"2nd, 3rd, 4th, 5th and raw 400..500 exact fifths (inclusive); report seed dependence and different dates",
        "primaryTimeCheck":"choose maximal number of seed-hit draws for grade 1 on first 125, keep all ties, no candidate if zero; describe latter 125 only",
        "controls":"archived tournament and same-pool uniform ten, additional to the 100; baseline choices and raw hashes reverified for all 6 previous sources in all 3 seeds",
        "upperInference":"paired first-prize comparisons using independent draw as unit, sign-randomization and Bonferroni for 200 comparisons",
        "fairReference":"fixed 10-ticket fair jackpot chance=10/C(45,6); compute exact distinct coverage and frozen-portfolio probability using unions over all 100 cases and 3 seeds, excluding controls",
        "salts":salts,"poolSeedSchedule":plan["seedPolicy"],"sharedPool":12000,"selected":10,
        "mix05Design":"two components from focus-count 0..6 and fractions in 5% increments; selected without historical target results by maximizing fair mass with conditional expected exact fifths in 415..485, minimizing mass below 200 as first tiebreak",
        "mix05ExpectedFifthsByWinningFocusCount":calibration(),
        "historicalDrawsHash":anchor["inputSha256"],"previousPlanHash":sha(REF/"plan.json"),
        "previousSourceHash":plan["sourceZipHash"],"previousThreeSeedHashes":prior_summary["seedLogSHA256"],
        "upstreamGeneratorSourceHash":plan["generatorSourceHash"],"sourceHash":sha(out/"source.zip"),
        "executableHash":sha(tmp/"driver"),"platform":platform.platform(),"python":platform.python_version()})
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(eval_seed,r,tmp/"driver",out,inputs) for r in range(3)]
        logs=[job.result() for job in jobs]
    rows=[]
    with ExitStack() as stack:
        files=[stack.enter_context(p.open()) for p in logs]
        for lines in zip(*files,strict=True):
            group=[json.loads(line) for line in lines]
            draw=1001+len(rows)
            assert [r["rep"] for r in group]==[0,1,2] and all(r["draw"]==draw and r["through"]==draw-1 for r in group)
            batches=[r["sources"] for r in group]
            for s in sources: assert len({b[s]["poolHash"] for b in batches})==3
            rows.append({"draw":draw,"replicas":batches})
    assert len(rows)==250 and rows[-1]["draw"]==1250
    result=summarize(rows,sources,methods)
    result["audit"]=audit(rows,sources,methods,{ref["draw"]:ref["winning"] for ref in inputs})
    totals=[sum(sum(c[g] for c in result["cells"][s][m]["counts"]) for s in sources for m in methods) for g in range(5)]
    assert totals==result["audit"]["totalGrades"]
    result.update({"status":"complete","draws":250,"sources":sources,"methods":methods,"rawTicketsGraded":90000000,
                   "finalExperimentalGames":750000,"additionalControlGames":150000,"seedLogHashes":[sha(p) for p in logs]})
    save(out/"summary.json",result)
    write_report(out,result,sources,methods)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-hundred-") as tmp:
            run(out,Path(tmp))
    except BaseException:
        save(out/"failure.json",{"status":"incomplete","exception":traceback.format_exc()})
        raise
