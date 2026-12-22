"""Replay the installed method and four paired raw-pool/final-selection settings."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import gzip
import hashlib
import json
import runpy
import shutil
import subprocess
import sys
import tempfile
import traceback
import zipfile

import numpy as np

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/"1001-1250-case10-95998-320000-20261206"
SOURCE=OLD/"run-20261206T132333Z-0dbc22f8"
INSTALLED=ROOT.parent/"1001-1250-case10-compression-40000-20261206"/"run-20261206T123702Z-b0b4eb52"
CASE95998=ROOT.parent/"1001-1250-case10-12155-160000-20261206"/"run-20261206T131427Z-06db16a4"
prior=runpy.run_path(str(OLD/"replay.py"))
base,engine,sha,save,start,send,mask,grade_final,decode=(
    prior[k] for k in ("base","engine","sha","save","start","send","mask","grade_final","decode"))
old_seeds=tuple(json.loads((CASE95998/"plan.json").read_text())["searchSalt"])
new_seeds=tuple(int.from_bytes(hashlib.sha256(f"lotto-raw10-donor-seven-plus-three-20261206-{n}".encode()).digest()[:8],"big") for n in range(3))
assert old_seeds==prior["prior"]["salts"]
assert len(set((*old_seeds,*new_seeds,*prior["fresh"],*prior["salts"],*prior["prior"]["prior"]["fresh"])))==15
names=("설치 기준 759번+1329번","10번+95998번","원본 보강만","7+3 선택만","원본 보강+7+3")
pool_ids=(0,1,2,1,2)


def run_seed(out,binary,refs,panel,rep,salt):
    path=out/f"{panel}-{rep}.jsonl.gz"
    with ExitStack() as stack:
        proc=start(stack,[binary])
        log=stack.enter_context(gzip.open(path,"xt",compresslevel=3))
        archive_phone=archive_case=None
        if panel=="reference":
            archive_phone=stack.enter_context(gzip.open(INSTALLED/f"search-{rep}.jsonl.gz","rt"))
            archive_case=stack.enter_context(gzip.open(CASE95998/f"search-{rep}.jsonl.gz","rt"))
        for ref in refs:
            draw=ref["draw"]
            seed=(0x541936faa08b+draw*1000003)^salt
            send(proc," ".join(map(str,(draw,rep,seed,*ref["panels"],*ref["past"])))+"\n")
            ready=proc.stdout.readline().split()
            assert ready==["READY",str(draw),str(rep)], (draw,rep,ready)
            pool_a,pool_b,pool_c,commit=proc.stdout.readline().split()
            assert all(len(x)==64 for x in (pool_a,pool_b,pool_c,commit))
            outside=base["line"](proc,2)
            assert all(0<=x<=3 for x in outside)
            games=[base["line"](proc,10) for _ in names]
            assert all(len(set(ten))==10 and all(0<m<1<<45 and m.bit_count()==6 for m in ten) for ten in games)
            assert games[3][:7]==games[1][:7] and games[4][:7]==games[2][:7]
            won=ref["winning"]
            send(proc,f"{draw} {mask(won[:6])} {mask(won[6:])}\n")
            raw=np.array(base["line"](proc,15)).reshape(3,5).tolist()
            packed=base["line"](proc,len(names))
            grades=[grade_final(ten,won)[1:] for ten in games]
            assert grades==decode(np.array(packed)).tolist()
            removed=base["line"](proc,1200)
            added=base["line"](proc,1200)
            assert len(set(removed+added))==2400
            assert all(0<m<1<<45 and m.bit_count()==6 for m in removed+added)
            removed_grades=grade_final(removed,won)[1:]
            added_grades=grade_final(added,won)[1:]
            assert raw[2]==[orig-before+after for orig,before,after in zip(raw[1],removed_grades,added_grades,strict=True)]
            if archive_phone is not None:
                phone=json.loads(archive_phone.readline())
                old=json.loads(archive_case.readline())
                assert (phone["draw"],phone["seed"])==(draw,rep)==(old["draw"],old["rep"])
                assert phone["bench"][:5]==raw[0] and phone["bench"][15]==packed[0], (draw,rep,"installed")
                assert phone["rawHashes"][0]==pool_b==old["rawHash"] and old["raw"]==raw[1], (draw,rep,"case 10")
                assert old["scores"][95998-1]==packed[1], (draw,rep,"95998")
            log.write(json.dumps(dict(draw=draw,rep=rep,seed=seed,rawHashes=[pool_a,pool_b,pool_c],commit=commit,
                raw=raw,final=grades,finalMasks=games,outsideMiddle=outside,
                directGrades=[grade_final(games[i][7:],won)[1:] for i in (3,4)],
                removedGrades=removed_grades,addedGrades=added_grades),separators=(",",":"))+"\n")
            if rep==0 and draw%50==0:
                log.flush()
                print(f'{("기존" if panel=="reference" else "새")} 시드 {draw}회차까지 완료',flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    return path


def read_logs(paths,count):
    raw=np.zeros((250,count,3,5),dtype=np.int32)
    final=np.zeros((250,count,5,5),dtype=np.int32)
    direct=np.zeros((250,count,2,5),dtype=np.int32)
    outside=np.zeros((250,count,2),dtype=np.int8)
    added=np.zeros((250,count,5),dtype=np.int32)
    removed=np.zeros_like(added)
    commits=set()
    for j,path in enumerate(paths):
        with gzip.open(path,"rt") as f:
            for i,line in enumerate(f):
                row=json.loads(line)
                assert (row["draw"],row["rep"])==(1001+i,j%3)
                assert row["commit"] not in commits
                commits.add(row["commit"])
                raw[i,j],final[i,j]=row["raw"],row["final"]
                direct[i,j],outside[i,j]=row["directGrades"],row["outsideMiddle"]
                added[i,j],removed[i,j]=row["addedGrades"],row["removedGrades"]
            assert i==249
    assert len(commits)==count*250
    assert (final<=raw[:,:,pool_ids,:]).all()
    assert (final.sum(axis=-1)<=10).all()
    return raw,final,direct,outside,added,removed


def summaries(raw,final,direct,outside,added,removed):
    hits=final.sum(axis=-1)>0
    batches=raw.shape[0]*raw.shape[1]
    output=[]
    for i,(name,raw_id) in enumerate(zip(names,pool_ids,strict=True)):
        groups=final[:,:,i,:]
        source=raw[:,:,raw_id,:]
        output.append(dict(id=i+1,name=name,rawAverage=float(source.sum(axis=2).mean()),
            rawCounts=source.sum(axis=(0,1)).tolist(), rawBatches400to500=int(((source.sum(axis=2)>=400)&(source.sum(axis=2)<=500)).sum()),
            finalCounts=groups.sum(axis=(0,1)).tolist(),hitBatches=int(hits[:,:,i].sum()),
            hitRate=float(hits[:,:,i].mean()),winningDraws=int(hits[:,:,i].any(axis=1).sum()),
            hitsBySeed=hits[:,:,i].sum(axis=0).tolist(),
            rareEvents=[[int(t+1001),int(j),int(g+1),int(groups[t,j,g])] for t,j,g in np.argwhere(groups[:,:,:3]>0)],
            directCounts=direct[:,:,i-3].sum(axis=(0,1)).tolist() if i>=3 else None,
            directOutsideMiddle=int(outside[:,:,i-3].sum()) if i>=3 else None))
    return dict(batches=batches,cases=output,donorCounts=added.sum(axis=(0,1)).tolist(),removedCounts=removed.sum(axis=(0,1)).tolist())


def paired(raw,final):
    hits=(final.sum(axis=-1)>0).astype(np.int32)
    source=raw.sum(axis=-1)
    changes=([(i,b,"hitRate",(hits[:,:,i]-hits[:,:,b]).mean(axis=1)) for b in (0,1) for i in (2,3,4)]+
        [(2,b,"rawAverage",(source[:,:,2]-source[:,:,b]).mean(axis=1)) for b in (0,1)])
    rng=np.random.default_rng(0x54CD32137)
    counts=rng.multinomial(250,np.full(250,1/250),size=30000)
    estimates=counts@np.column_stack([diff for _,_,_,diff in changes])/250
    alpha=.05/(2*len(changes))
    limits=np.quantile(estimates,[alpha,1-alpha],axis=0).T
    return [dict(case=i+1,baseline=b+1,metric=metric,delta=float(diff.mean()),adjustedInterval=limit.tolist())
            for (i,b,metric,diff),limit in zip(changes,limits,strict=True)]


def write_report(out,result):
    lines=["10번 원본 보강과 95998번 7+3 선택 비교","",
           "1001~1250회를 비교했다. 회차마다 추첨 전 데이터와 동일한 시드를 다섯 방식에 사용했다.",
           "설치 기준은 앱의 759번+1329번을 C++ 연구 엔진에서 재현했다.",
           "당첨 회차 비율은 동일 회차·시드의 최종 10개 중 5등 이상이 한 게임이라도 있는 비율이다.",
           "한 회차의 여러 시드는 독립 추첨으로 세지 않았다. 기준 시드와 새 시드는 같은 과거 250회의 결과를 사용했다.",
           "원본 보강은 10번에서 시드로 10,800게임을 남긴 뒤, 759번에만 있는 조합 1,200개를 드문 세 번호 조합 순으로 넣었다.",
           "7+3 방식은 95998번 순서의 처음 7게임을 유지한다. 3게임은 12,000개에서 새로운 네·다섯 번호 조합이 가장 많은 순으로 고른다.",""]
    for title,key in (("두 시드 묶음 합계","combined"),("이전에 사용한 시드 3개","reference"),("새 시드 3개","fresh")):
        summary=result[key]
        lines.extend([title,""])
        for row in summary["cases"]:
            lines.append(f'{row["name"]} | 원본 평균 {row["rawAverage"]:.3f}게임 | '
                         f'당첨 {row["hitBatches"]}/{summary["batches"]} ({100*row["hitRate"]:.2f}%) | '
                         f'고유 당첨 회차 {row["winningDraws"]}/250 | 5·4·3·2·1등 {row["finalCounts"][::-1]}')
        lines.append("")
    lines.append("두 시드 묶음을 합친 회차 단위 다중 비교 보정 구간")
    for x in result["paired"]:
        factor,unit=(100,"%p") if x["metric"]=="hitRate" else (1,"게임")
        lower,upper=x["adjustedInterval"]
        lines.append(f'{names[x["case"]-1]} | {names[x["baseline"]-1]} 대비 '
                     f'{factor*x["delta"]:+.3f}{unit} [{factor*lower:+.3f}, {factor*upper:+.3f}]{unit}')
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def reuse_fresh(out, previous, binary, refs):
    plan=json.loads((previous/"plan.json").read_text())
    assert plan["sourceSha256"]==sha(previous/"source.zip") and plan["binarySha256"]==sha(binary)
    assert tuple(plan["freshSeeds"])==new_seeds and tuple(plan["cases"])==names
    restored=[]
    for rep,salt in enumerate(new_seeds):
        path=previous/f"fresh-{rep}.jsonl.gz"
        with gzip.open(path,"rt") as f:
            for line,ref in zip(f,refs,strict=True):
                row=json.loads(line)
                draw=ref["draw"]
                assert (row["draw"],row["rep"],row["seed"])==(draw,rep,(0x541936faa08b+draw*1000003)^salt)
                assert [grade_final(ten,ref["winning"])[1:] for ten in row["finalMasks"]]==row["final"]
        target=out/path.name
        shutil.copyfile(path,target)
        assert sha(path)==sha(target)
        restored.append(target)
    return restored


def replay(out,temp,reuse=None):
    source_summary=json.loads((SOURCE/"summary.json").read_text())
    assert source_summary["status"]=="complete"
    assert sha(SOURCE/"source.zip")==source_summary["sourceSha256"]
    for root in (INSTALLED,CASE95998):
        prior_summary=json.loads((root/"summary.json").read_text())
        assert prior_summary["status"]=="complete"
        assert [sha(root/f"search-{r}.jsonl.gz") for r in range(3)]==prior_summary["logs"]["search"]
    older=prior["prior"]["prior"]["prior"]["previous"]["previous"]["previous"]["old"]
    refs,manifest=older["old"]["old"]["old"]["prior"]["third"]["inputs"]()
    history=[mask(r[:6]) for r in engine["load_draws"]()]
    assert [r["draw"] for r in refs]==list(range(1001,1251))
    for r in refs:
        draw=r["draw"]
        r["past"]=history[draw-313:draw-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(SOURCE/"source.zip") as z:
        for name in z.namelist():
            if name.endswith((".cpp",".hpp")) and name not in ("driver.cpp","raw10.hpp"):
                (temp/name).write_bytes(z.read(name))
    binary=temp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(temp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for file in (ROOT/"driver.cpp",ROOT/"inputs.hpp",ROOT/"replay.py",*sorted(temp.glob("*.cpp")),*sorted(temp.glob("*.hpp"))):
            z.write(file,file.name)
    save(out/"plan.json",dict(caseCount=len(names),cases=names,caseRawIndices=pool_ids,draws=[1001,1250],
        referenceSeeds=old_seeds,freshSeeds=new_seeds,sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),
        parentSourceSha256=source_summary["sourceSha256"],rawInputSha256=manifest["inputSha256"],
        keep10=10800,unique759Donors=1200,donorScore="Sum of floor(10000/(1+current triple frequency)), update after each pick",
        rescueRule="First 7 output positions of case 95998, then maximize the number of newly covered 4- and 5-subsets with fixed seeded ties",
        statistic="Equal weight for actual draws, average over the same six seeds. Separate original and fresh-seed panels.",
        uncertainty="Resample 250 actual draw rows, not the six seed repetitions as independent observations. Paired 30,000 samples."))
    restored=reuse_fresh(out,reuse,binary,refs) if reuse is not None else []
    with ProcessPoolExecutor(max_workers=3) as workers:
        groups=[("reference",old_seeds)] if restored else [("reference",old_seeds),("fresh",new_seeds)]
        logs=[]
        for panel,seeds in groups:
            futures=[workers.submit(run_seed,out,binary,refs,panel,rep,salt) for rep,salt in enumerate(seeds)]
            logs.extend(f.result() for f in futures)
    logs.extend(restored)
    data=read_logs(logs,6)
    result=dict(status="complete",caseCount=len(names),drawCount=250,caseBatches=1500,totalBatches=7500,
        sourceSha256=sha(out/"source.zip"),logHashes=[sha(path) for path in logs],
        combined=summaries(*data),reference=summaries(*(x[:,:3] for x in data)),fresh=summaries(*(x[:,3:] for x in data)),
        paired=paired(*data[:2]),reusedFreshRun=reuse.name if reuse is not None else None)
    assert [x["hitBatches"] for x in result["reference"]["cases"][:2]]==[150,218]
    write_report(out,result)
    result["reportSha256"]=sha(out/"결과.txt")
    save(out/"summary.json",result)


if __name__=="__main__":
    output=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    output.mkdir()
    print(output,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-95998-seven-three-") as temp:
        try:
            replay(output,Path(temp),Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
        except BaseException:
            save(output/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
