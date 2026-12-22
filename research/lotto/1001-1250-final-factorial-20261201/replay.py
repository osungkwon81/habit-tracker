"""Fixed 6-by-5 retrospective 6/45 factorial, including two control selectors and three RNG seeds."""
import hashlib
import json
import os
import platform
import runpy
import subprocess
import sys
import tempfile
import traceback
import zipfile
from array import array
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ROOT=Path(__file__).resolve().parent
TWENTY=ROOT.parent/"1001-1250-twenty-compressions-20261201"
ARCHIVE=ROOT.parent/"1001-1250-diverse-portfolios-20261201/run-20261201T134221Z-96658b43"
previous=runpy.run_path(str(TWENTY/"replay.py"))
original,engine,raw=(previous[k] for k in ("original","engine","raw"))
sha,save,read,read_rows=(previous[k] for k in ("sha","save","read","read_rows"))
sources={"2.50":"기존 가중치 2.50배","3.50":"기존 가중치 3.50배","quota3":"핵심 번호 3개 고정",
         "hedge":"핵심 번호 2개·5개 반반","panels":"빈도·공백·증가율 세 그룹","blockPairs":"세 기간 번호쌍 결합"}
methods={"swap":"모의추첨으로 1게임씩 교체","lexicase":"과거 8구간 순서 바꿔 선발",
         "walk":"번호쌍을 따라 이동","particles":"움직이는 핵심번호 추정","experts":"과거 구간별 양방향 배정"}
controls=("tournament","random")
salts=(0,0x89f60476a2,0x6734f109d3)


def compile_tools(out,tmp):
    with zipfile.ZipFile(ARCHIVE/"source.zip") as z:
        (tmp/"tournament_archive.hpp").write_bytes(z.read("tournament_archive.hpp"))
    for name in ("driver","null"):
        subprocess.run(["clang++","-std=c++17","-O3","-I",tmp,ROOT/(name+".cpp"),"-o",tmp/name],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for file in ("driver.cpp","null.cpp","selectors.hpp","sources.hpp","policies.hpp","analyze.py","report.py","replay.py"):
            z.write(ROOT/file,file)
        z.write(tmp/"tournament_archive.hpp","tournament_archive.hpp")


def line(proc,size):
    values=list(map(int,proc.stdout.readline().split()))
    if len(values)!=size:
        raise RuntimeError(f"expected {size} values; selector returned {len(values)}")
    return values


def pool_hash(pool):
    buf=array("Q",pool)
    if sys.byteorder!="little": buf.byteswap()
    return hashlib.sha256(buf.tobytes()).hexdigest()


def eval_seed(rep,exe,out,inputs):
    path=out/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc=original["bridge"]["start"](stack,[exe])
        log=stack.enter_context(path.open("x"))
        for ref in inputs:
            draw,history,focus,focus_mask=ref["draw"],ref["history"],ref["top15"],ref["focusMask"]
            gen_seed=ref["poolSeed"] ^ salts[rep]
            alg_seed=(0x541936faa08b + draw*1000003) ^ salts[rep]
            labels=original["trial"]["prior"]["trend"]["label_order"]([n-1 for n in focus])
            pools={w:list(original["ordered_pool"](w,gen_seed,labels)) for w in ("2.50","3.50")}
            msg=f"{draw} {rep} {focus_mask} {alg_seed}\n"+" ".join(map(str,history))+"\n"
            for pool in pools.values():
                msg+=" ".join(map(str,pool))+"\n"
            original["bridge"]["send"](proc,msg)
            if line(proc,2)!=[draw,rep]:
                raise RuntimeError(f"selector lost synchronization in draw {draw}, replicate {rep}")
            selected={}
            for name in sources:
                if name not in pools:
                    pools[name]=line(proc,12000)
                pool=pools[name]
                assert len(pool)==len(set(pool))==12000 and all(m>0 and m.bit_length()<=45 and m.bit_count()==6 for m in pool)
                if name=="quota3":
                    assert all((m&focus_mask).bit_count()==3 for m in pool)
                if name=="hedge":
                    assert all((m&focus_mask).bit_count()==(5 if i%2 else 2) for i,m in enumerate(pool))
                batches={}
                for method in (*methods,*controls):
                    slots=line(proc,10)
                    assert len(set(slots))==10 and all(0<=s<12000 for s in slots)
                    batches[method]=[pool[s] for s in slots]
                selected[name]=batches
            # The selector input contains only T-1 and earlier. Open T's result after all choices are fixed.
            actual=ref["winning"]
            main=previous["mask"](actual[:6])
            bonus=previous["mask"](actual[6:])
            row={}
            for name,batches in selected.items():
                counts=engine["grade"](pools[name],actual)
                if rep==0 and name in ("2.50","3.50"):
                    assert counts==ref["originalCounts"][name]
                    assert batches["tournament"]==ref["originalTournament"][name]
                result={}
                for method,games in batches.items():
                    grades=previous["base"]["previous"]["grade"](games,main,bonus)
                    for game,grade in zip(games,grades,strict=True):
                        matches=sum(bool(game & (1 << (n-1))) for n in actual[:6])
                        independent=(2 if game&bonus else 3) if matches==5 else {6:1,4:4,3:5}.get(matches,0)
                        assert grade==independent and counts[grade]>0
                    result[method]={"games":games,"grades":grades}
                row[name]={"raw":counts,"poolHash":pool_hash(pools[name]),"choices":result}
            log.write(json.dumps({"draw":draw,"through":draw-1,"rep":rep,"sources":row},separators=(",",":"))+"\n")
            log.flush()
            if draw%25==0:
                os.fsync(log.fileno())
                if rep==0: print(f"primary seed through {draw}",flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    return path


def get_inputs():
    anchor=read(ARCHIVE/"plan.json")
    assert sha(ARCHIVE/"source.zip")==anchor["currentSourceZipSha256"]
    assert sha(ARCHIVE/"rounds.jsonl")==read(ARCHIVE/"summary.json")["roundsSha256"]
    raw_manifest=read(TWENTY/"run-20261201T133212Z-b41f7699"/"plan.json")
    assert raw_manifest["fixedSourceZipSha256"]==anchor["priorSourceZipSha256"]
    assert raw_manifest["rawRowsSha256"]==anchor["rawRowsSha256"]
    anchor["rawPrizesSha256"]=raw_manifest["rawPrizesSha256"]
    assert sha(raw/"rounds.jsonl")==anchor["rawRowsSha256"] and sha(raw/"prizes.json")==anchor["rawPrizesSha256"]
    assert sha(engine["SOURCE"])==anchor["inputSha256"]
    draws=engine["load_draws"]()
    refs=read_rows(raw/"rounds.jsonl")
    prizes=read(raw/"prizes.json")["byRound"]
    inputs=[]
    with (ARCHIVE/"rounds.jsonl").open() as old_log:
        for ref,prize,prior_line in zip(refs,prizes,old_log,strict=True):
            prior=json.loads(prior_line)
            draw=ref["draw"]
            assert draw==1001+len(inputs)==prior["draw"]==prize["draw"]
            assert ref["poolSeed"]==0x145B2+draw*1000003 and ref["historyThrough"]==prior["historyThrough"]==draw-1
            assert draws[draw-1]==prize["winningMain"]+[prize["bonus"]]
            history=[previous["mask"](v[:6]) for v in draws[draw-157:draw-1]]
            assert len(history)==156 and len(set(ref["top15"]))==15
            inputs.append({"draw":draw,"poolSeed":ref["poolSeed"],"history":history,"top15":ref["top15"],
                           "focusMask":previous["mask"](ref["top15"]),"winning":draws[draw-1],
                           "originalCounts":{w:prize["cases"][w]["counts"] for w in ("2.50","3.50")},
                           "originalTournament":{w:prior["original"][w]["tournament"]["games"] for w in ("2.50","3.50")}})
    assert len(inputs)==250 and inputs[-1]["draw"]==1250
    return inputs,anchor


def fair_check(rows,result,exe):
    lines=[]
    for row in rows:
        sets=(rep[s]["choices"][m]["games"] for s in sources for m in methods for rep in row["replicas"])
        lines.append(str(row["draw"])+" "+" ".join(str(mask) for batch in sets for mask in batch))
    run=subprocess.run([exe],input="\n".join(lines)+"\n",text=True,capture_output=True,check=True)
    simulated=[list(map(int,line.split())) for line in run.stdout.splitlines()]
    assert len(simulated)==1024 and all(len(v)==3 for v in simulated)
    cells=[result["cells"][s][m] for s in sources for m in methods]
    observed=(max(sum(c["high"]) for c in cells),sum(c["seedsWithHigh"]>=2 for c in cells),
              sum(c["seedsWithHigh"]>=1 for c in cells))
    answer={}
    for i,key in enumerate(("maxSum","repeatMethods","anyMethods")):
        v=sorted(r[i] for r in simulated)
        answer[key]={"observed":observed[i],"mean":sum(v)/1024,"central95":[v[25],v[998]],
                     "replicationsAtLeastObserved":sum(x>=observed[i] for x in v)}
    return answer


def run(out,tmp):
    from analyze import summarize
    from report import write_report
    inputs,anchor=get_inputs()
    compile_tools(out,tmp)
    save(out/"plan.json",{
        "scope":"historical exploratory final round of comparisons; draws 1001..1250 previously examined",
        "draws":[1001,1250],"pools":sources,"selectors":methods,"rawSize":12000,"finalGamesPerCell":10,
        "seedSalts":salts,"seedPolicy":"seed 0 reproduces archived weighted sources. Two additional salts change pool AND selector RNG. Common within source comparisons. Actual draw never used for seeding.",
        "primary":"mean over 250 draw-level proportions of the 3 seed batches retaining at least one 3rd or better (5 or 6 main hits); preserve ties",
        "secondary":"exact grade counts separately for each seed; distinct winning rounds; scores by temporal half; retention denominator is raw pool upper hit draws for each seed",
        "rawGoal":"exactly 3 main hits, 400..500 inclusive per pool; also >=400 and <200",
        "controls":"archived tournament algorithm and uniform ten on identical pool for each cell and seed. 30 new factorial workflows; controls are extra.",
        "timeCheck":"select on first 125 using high-hit counts over seeds then seeds with a hit then fourth-or-better total then declaration order; report last 125 descriptively",
        "null":"1024 synthetic fair 250-draw sequences on frozen selected portfolios, shared across all 30 workflows and three seeds; diagnostic not future validation",
        "inference":"paired by draw after averaging across three seeds; exact sign-randomization and 60-comparison Bonferroni; previously inspected draws not independent validation",
        "archiveDrawsSha256":anchor["inputSha256"],"rawMetadataHash":anchor["rawRowsSha256"],"archivePrizeHash":anchor["rawPrizesSha256"],
        "archiveSourceZipHash":anchor["currentSourceZipSha256"],"generatorSourceHash":sha(previous["prev"]["base"]["previous"]["TEN"]/"replay.py"),
        "sourceZipHash":sha(out/"source.zip"),"selectorBinaryHash":sha(tmp/"driver"),"nullBinaryHash":sha(tmp/"null"),
        "platform":platform.platform(),"python":platform.python_version()})
    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs=[workers.submit(eval_seed,i,tmp/"driver",out,inputs) for i in range(3)]
        logs=[j.result() for j in jobs]
    batches=[read_rows(path) for path in logs]
    rows=[]
    for group in zip(*batches,strict=True):
        draw=1001+len(rows)
        assert [r["rep"] for r in group]==[0,1,2] and all(r["draw"]==draw and r["through"]==draw-1 for r in group)
        row={"draw":draw,"replicas":[r["sources"] for r in group]}
        for s in sources:
            assert len({r[s]["poolHash"] for r in row["replicas"]})==3
        rows.append(row)
    assert len(rows)==250 and rows[-1]["draw"]==1250
    result=summarize(rows,sources,methods)
    result["fair"]=fair_check(rows,result,tmp/"null")
    result.update({"status":"complete","sources":sources,"methods":methods,"uniqueDraws":len(rows),
                   "rawTicketsGraded":54000000,"experimentalFinalGamesGraded":225000,"additionalControlGamesGraded":90000,
                   "seedLogSHA256":[sha(p) for p in logs]})
    save(out/"summary.json",result)
    write_report(out,result,sources,methods)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-final-factorial-") as tmp:
            run(out,Path(tmp))
    except BaseException:
        save(out/"failure.json",{"status":"incomplete","exception":traceback.format_exc()})
        raise
