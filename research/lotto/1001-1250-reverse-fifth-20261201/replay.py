"""Keep a blinded fraction of historical jackpot-producing pools, then supplement for exact fifth prizes."""
import json
import os
import platform
import runpy
import subprocess
import tempfile
import traceback
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT=Path(__file__).resolve().parent
HUNDRED=ROOT.parent/"1001-1250-hundred-factorial-20261201"
REF=HUNDRED/"run-20261201T140805Z-e8648639"
old=runpy.run_path(str(HUNDRED/"replay.py"))
base,previous,original,engine,salts=(old[k] for k in ("base","previous","original","engine","salts"))
sha,save,read,read_rows=(old[k] for k in ("sha","save","read","read_rows"))
DIVERSE=base["ARCHIVE"]
parents={n:old["sources"][n] for n in ("3.50","quota3","hedge","panels","blockPairs","panel222","neighbours","far39")}
parents.update({"2.75":"기존 가중치 2.75배","uniform":"균등 원본"})
donors={"fixed":"핵심 0개·5개를 9:1로 보충","fair":"전체 조합 기준 보충 비율 조정",
        "conditional":"기존 원본 기준 보충 비율 조정","shell":"원본 중심과 세 번호를 공유",
        "calibrated":"가상 1등 12개로 보충 블록 선택"}
recipes={f"{rate}_{k}":f"{rate}% 유지 · {label}" for rate in (40,75) for k,label in donors.items()}


def archives():
    hp,hs=read(REF/"plan.json"),read(REF/"summary.json")
    dp,ds=read(DIVERSE/"plan.json"),read(DIVERSE/"summary.json")
    assert hs["status"]==ds["status"]=="complete"
    assert sha(REF/"source.zip")==hp["sourceHash"] and sha(DIVERSE/"source.zip")==dp["currentSourceZipSha256"]
    assert sha(DIVERSE/"rounds.jsonl")==ds["roundsSha256"]
    assert [sha(REF/f"seed-{s}.jsonl") for s in range(3)]==hs["seedLogHashes"]
    # The eight winning source families in the last run and the two independently archived earlier sources.
    assert {n for n,v in hs["raw"].items() if sum(v["jackpotRounds"])}==set(list(parents)[:8])
    refs,anchor=base["get_inputs"]()
    prize_file=base["raw"]/"prizes.json"
    assert sha(prize_file)==anchor["rawPrizesSha256"]
    with (DIVERSE/"rounds.jsonl").open() as lines:
        for ref,prize,line in zip(refs,read(prize_file)["byRound"],lines,strict=True):
            historical=json.loads(line)
            assert ref["draw"]==prize["draw"]==historical["draw"]
            ref["counts275"]=prize["cases"]["2.75"]["counts"]
            ref["uniformHash6"]=historical["sourceHashes"]["uniform"]
            ref["uniformCounts"]=historical["sources"]["uniform"]["rawCounts"]
    assert any(r["counts275"][1] for r in refs) and any(r["uniformCounts"][1] for r in refs)
    return refs,hs,anchor


def build(out,tmp):
    with zipfile.ZipFile(REF/"source.zip") as z:
        for n in ("sources.hpp","additional.hpp"): (tmp/n).write_bytes(z.read(n))
    with zipfile.ZipFile(DIVERSE/"source.zip") as z:
        (tmp/"rawpools.hpp").write_bytes(z.read("rawpools.hpp"))
    subprocess.run(["clang++","-O3","-std=c++17","-I",tmp,ROOT/"driver.cpp","-o",tmp/"driver"],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for f in [*(ROOT/n for n in ("driver.cpp","bands.hpp","scenarios.hpp","analyze.py","report.py","replay.py")),
                  *(tmp/n for n in ("sources.hpp","additional.hpp","rawpools.hpp"))]:
            z.write(f,f.name)


def eval_seed(rep,exe,out,refs):
    filename=out/f"seed-{rep}.jsonl"
    audited=set()
    with ExitStack() as stack:
        proc=original["bridge"]["start"](stack,[exe])
        prior=stack.enter_context((REF/f"seed-{rep}.jsonl").open())
        log=stack.enter_context(filename.open("x"))
        for ref,prior_line in zip(refs,prior,strict=True):
            draw=ref["draw"]
            algseed=(0x541936faa08b+draw*1000003)^salts[rep]
            useed=(0x1bcb86f52a9057+draw*1000003)^salts[rep]
            labels=original["trial"]["prior"]["trend"]["label_order"]([n-1 for n in ref["top15"]])
            weighted={w:list(original["ordered_pool"](w,ref["poolSeed"]^salts[rep],labels)) for w in ("3.50","2.75")}
            msg=f"{draw} {rep} {ref['focusMask']} {algseed} {useed}\n"+" ".join(map(str,ref["history"]))+"\n"
            for pool in weighted.values(): msg+=" ".join(map(str,pool))+"\n"
            original["bridge"]["send"](proc,msg)
            if proc.stdout.readline().split()!=["READY",str(draw),str(rep)]:
                raise RuntimeError(f"uncommitted generation at {draw}/{rep}")
            commits={}
            archived=json.loads(prior_line)
            assert archived["draw"]==draw and archived["rep"]==rep and archived["through"]==draw-1
            for p in parents:
                hashes=proc.stdout.readline().split()
                assert len(hashes)==12 and all(len(h)==64 for h in [hashes[0],*hashes[2:]])
                if p not in ("2.75","uniform"):
                    assert hashes[0]==archived["sources"][p]["poolHash"]
                if p in weighted: assert hashes[0]==base["pool_hash"](weighted[p])
                if p=="uniform" and rep==0: assert hashes[1]==ref["uniformHash6"]
                commits[p]=hashes
            # Release the answer only after all 100 actual ordered output pools have been hashed.
            actual=ref["winning"]
            main,bonus=previous["mask"](actual[:6]),previous["mask"](actual[6:])
            original["bridge"]["send"](proc,f"{draw} {main} {bonus}\n")
            data={}
            for i,p in enumerate(parents):
                counts=base["line"](proc,6)
                assert sum(counts)==12000 and counts[1] in (0,1)
                if p not in ("2.75","uniform"): assert counts==archived["sources"][p]["raw"]
                if p in weighted: assert counts==engine["grade"](weighted[p],actual)
                if rep==0 and p=="2.75": assert counts==ref["counts275"]
                if rep==0 and p=="uniform": assert counts==ref["uniformCounts"]
                cases={}
                for j,r in enumerate(recipes):
                    overlap,protected,a,b,t,*grades=base["line"](proc,11)
                    kept=4800 if j<5 else 9000
                    assert sum(grades)==12000 and kept<=overlap<=12000 and grades[1] in (0,1)
                    assert protected in (0,1) and (not protected or counts[1]==grades[1]==1)
                    h=commits[p][j+2]
                    if draw-1001==((i*10+j)*37+17+rep*23)%250:
                        pool=base["line"](proc,12000)
                        assert len(set(pool))==12000 and all(m>0 and m.bit_length()<=45 and m.bit_count()==6 for m in pool)
                        assert base["pool_hash"](pool)==h and engine["grade"](pool,actual)==grades
                        assert int(main in pool[:kept])==protected and int(main in pool)==grades[1]
                        if j%5<3:
                            histogram=Counter((m&ref["focusMask"]).bit_count() for m in pool[kept:])
                            expected=Counter()
                            expected[a]+=(12000-kept)*t//20
                            expected[b]+=(12000-kept)*(20-t)//20
                            assert histogram==+expected
                        audited.add((p,r))
                    cases[r]={"counts":grades,"overlap":overlap,"protectedFirst":protected,"design":[a,b,t],"hash":h}
                data[p]={"parent":counts,"parentHash":commits[p][0],"cases":cases}
            log.write(json.dumps({"draw":draw,"historyThrough":draw-1,"rep":rep,"sources":data},separators=(",",":"))+"\n")
            log.flush()
            if draw%25==0:
                os.fsync(log.fileno())
                if rep==0: print(f"baseline seed through {draw}",flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    assert len(audited)==100
    return filename


def run(out,tmp):
    from analyze import summarize
    from report import write_report
    refs,prior,anchor=archives()
    build(out,tmp)
    save(out/"plan.json",{"purpose":"Explore exact fifths in full 12000-ticket pools descended from ten previously observed raw jackpot source families; no final-ten compression",
        "parents":parents,"recipes":recipes,"sourcesChosenPostHoc":"eight in the last 100-case study, plus 2.75x and uniform with documented earlier jackpot; source choice conditions on past results, no target numbers or winning slots given to the generators",
        "draws":[1001,1250],"prefix":"draw T uses only prior data, latest 156 completed main draws, precomputed top15 from source history",
        "seeds":salts,"retention":"one outcome-independent permutation per parent draw/seed; 40% and 75% prefixes nested and shared by all five recipes; regenerate to exactly 12000 distinct tickets; unprotected parents may re-enter",
        "primary":"frequency of 400..500 inclusive exact fifth games; rank across three within-date seeds, alongside the unchanged parent and subset of variants retaining every observed old jackpot",
        "joint":"count the old jackpots retained, lost and newly gained, and jackpots with 400..500 fifths in the very same pool/draw/seed; conditional-on-jackpot view is descriptive",
        "secondary":"mean, median, >=400, >=500, below200 exact fifths; original-versus-variant counts at parent jackpot opportunities",
        "uncertainty":"exact round-level sign-flip and Bonferroni for 100 comparisons vs matched parents, 95% per-pair interval; pick largest paired gain in first125 then describe last125, both previously inspected",
        "outcomeRelease":"all 100 candidate-pool hashes read before passing that draw's winning masks into scoring process",
        "verification":"each method/seed independently regraded on a predetermined draw (300 full pools); parent SHA against all last-study source rows, uniform earlier reference seed; 2.75 original verified with archived outcomes and source generator",
        "previousEvidence":{"lastSummary":sha(REF/"summary.json"),"lastSource":sha(REF/"source.zip"),"priorSeedLogs":prior["seedLogHashes"],"uniformArchive":sha(DIVERSE/"source.zip"),"draws":anchor["inputSha256"]},
        "runtime":platform.platform(),"sourceSha256":sha(out/"source.zip"),"binarySha256":sha(tmp/"driver")})
    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs=[workers.submit(eval_seed,s,tmp/"driver",out,refs) for s in range(3)]
        logs=[j.result() for j in jobs]
    rows=[]
    unique_counts=[]
    with ExitStack() as stack:
        files=[stack.enter_context(f.open()) for f in logs]
        for triple in zip(*files,strict=True):
            group=[json.loads(x) for x in triple]
            d=1001+len(rows)
            assert [g["rep"] for g in group]==[0,1,2] and all(g["draw"]==d and g["historyThrough"]==d-1 for g in group)
            for g in group:
                unique_counts.append(len({c["hash"] for p in g["sources"].values() for c in p["cases"].values()}))
            rows.append({"draw":d,"replicas":[g["sources"] for g in group]})
    result=summarize(rows,parents,recipes)
    result.update({"status":"complete","rawCases":100,"distinctDraws":len(rows),"seedCount":3,
                   "variantTicketsGraded":900000000,"additionalParentTicketsGraded":90000000,
                   "independentlyCheckedFullPools":300,"uniqueVariantHashesPerRoundSeed":{"min":min(unique_counts),"mean":sum(unique_counts)/len(unique_counts),"max":max(unique_counts)},
                   "seedLogHashes":[sha(f) for f in logs],"parents":parents,"recipes":recipes})
    save(out/"summary.json",result)
    write_report(out,result,parents,recipes)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-reverse-") as tmp: run(out,Path(tmp))
    except BaseException:
        save(out/"failure.json",{"status":"incomplete","exception":traceback.format_exc()})
        raise
