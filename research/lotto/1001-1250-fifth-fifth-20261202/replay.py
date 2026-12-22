"""Replay 800 new descendants of cases 242 and 52 with strictly historical inputs."""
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
FOURTH=ROOT.parent/"1001-1250-fourth-fifth-20261202"
REF=FOURTH/"run-20261202T133221Z-9eb526b5"
fourth=runpy.run_path(str(FOURTH/"replay.py"))
third=fourth["prior"]
second=third["prev"]
reference_paths=(third["REF"],fourth["REF"],REF,second["REFERENCE"])
base,engine,salts,sha,save,start,send,mask,stats=(fourth[k] for k in ("base","engine","salts","sha","save","start","send","mask","stats"))

sources=("이전 242번 원본","이전 52번 원본")
retentions=("무작위 유지","52·242번 공통 조합 우선","앱 원본에 있는 조합 우선","최근 52회 번호쌍 우선")
rates=(80,90,95,97.5,99)
banks=("앱·초기 원본 합집합","장기 핵심을 쓴 이전 51번","기존 조합과 앱 조합에서 세 번호씩",
       "균등과 과거 당첨 조합 주변 혼합")
choices=("무작위","여러 원본에 있는 번호 조합 우선","5등 목표 근처에서 보충","드문 번호쌍 우선",
         "5등 목표와 원본 공통점 혼합")
cases=[(src,r,p,b,c) for src in sources for r in retentions for p in rates for b in banks for c in choices]


def grade_seed(rep,exe,out,refs):
    checked=set()
    path=out/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc=start(stack,[exe])
        streams=[stack.enter_context((p/f"seed-{rep}.jsonl").open()) for p in reference_paths]
        log=stack.enter_context(path.open("x"))
        for ref,second_line,third_line,fourth_line,app_line in zip(refs,*streams,strict=True):
            draw=ref["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(proc," ".join(map(str,(draw,rep,seed,*ref["panels"],*ref["recent"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(draw),str(rep)]
            second_row,third_row,fourth_row,app_row=map(json.loads,(second_line,third_line,fourth_line,app_line))
            assert all(r["draw"]==draw and r["historyThrough"]==draw-1 and r["rep"]==rep
                       for r in (second_row,third_row,fourth_row,app_row))
            records=(app_row["sources"]["hedge"]["cases"]["40_fair"],third_row["cases"][51],
                {"hash":fourth_row["orderedPoolHashes"][241],"counts":fourth_row["counts"][241]},second_row["cases"][50])
            assert [proc.stdout.readline().strip() for _ in records]==[x["hash"] for x in records]
            hashes=[proc.stdout.readline().strip() for _ in cases]
            assert len(set(hashes))==800 and all(len(h)==64 for h in hashes)
            main,bonus=mask(ref["winning"][:6]),mask(ref["winning"][6:])
            send(proc,f"{draw} {main} {bonus}\n")
            comparisons=[base["line"](proc,6) for _ in records]
            assert comparisons==[x["counts"] for x in records]
            results=[]
            for i,h in enumerate(hashes):
                score=base["line"](proc,6)
                assert score[1]<=1 and sum(score)==12000
                if rep<2 and (37*i+17+rep*23)%250==draw-1001:
                    pool=base["line"](proc,12000)
                    assert len(set(pool))==12000 and all(m.bit_count()==6 and m.bit_length()<=45 for m in pool)
                    assert base["pool_hash"](pool)==h and engine["grade"](pool,ref["winning"])==score
                    checked.add(i)
                results.append(score)
            log.write(json.dumps(dict(draw=draw,historyThrough=draw-1,rep=rep,references=comparisons,
                counts=results,orderedPoolHashes=hashes),separators=(",",":"))+"\n")
            log.flush()
            if rep==0 and draw%25==0:
                print(f"기준 시드 {draw}회차까지 채점 완료",flush=True)
        proc.stdin.close()
        assert proc.wait()==0 and len(checked)==(800 if rep<2 else 0)
    return path


def analyze(rows):
    def counts(f):
        return [[f(g[seed]) for g in rows] for seed in range(3)]
    def metrics(series):
        m=stats["metrics"]([[v[5] for v in g] for g in series],[[v[1] for v in g] for g in series])
        m["second"]=[sum(v[2] for v in s) for s in series]
        m["third"]=[sum(v[3] for v in s) for s in series]
        m["joint400plus"]=[sum(v[1] and v[5]>=400 for v in s) for s in series]
        return m
    app,ref52,ref242,ref51=[counts(lambda r:r["references"][i]) for i in range(4)]
    def diff(w,z,lo,hi):
        return [sum((lo<=w[s][i][5]<=hi)-(lo<=z[s][i][5]<=hi) for s in range(3)) for i in range(250)]
    updated=[]
    for i,(source,rule,rate,bank,choice) in enumerate(cases):
        series=counts(lambda r:r["counts"][i])
        parent=ref242 if source==sources[0] else ref52
        m=metrics(series)
        events=[]
        for s,g in enumerate(series):
            for t,v in enumerate(g):
                a,b,c=app[s][t],ref52[s][t],ref242[s][t]
                if v[1] or a[1] or b[1] or c[1]:
                    events.append(dict(draw=t+1001,seed=s,first=v[1],appFirst=a[1],first52=b[1],first242=c[1],
                        newFifth=v[5],appFifth=a[5],fifth52=b[5],fifth242=c[5]))
        band=diff(series,parent,400,500)
        above=diff(series,parent,400,12000)
        m.update(id=i+1,source=source,retention=rule,retainedPct=rate,bank=bank,choice=choice,
            keptApp=sum(e["first"]*e["appFirst"] for e in events),kept52=sum(e["first"]*e["first52"] for e in events),
            kept242=sum(e["first"]*e["first242"] for e in events),events=events,
            gainBandVs242=sum(diff(series,ref242,400,500)),gain400plusVs242=sum(diff(series,ref242,400,12000)),
            gainBandVsApp=sum(diff(series,app,400,500)),gain400plusVsApp=sum(diff(series,app,400,12000)),
            gainBandFirst125=sum(band[:125]),gainBandLast125=sum(band[125:]),
            gain400plusFirst125=sum(above[:125]),gain400plusLast125=sum(above[125:]))
        updated.append(m)
    return dict(app=metrics(app),case52=metrics(ref52),case242=metrics(ref242),case51=metrics(ref51),cases=updated)


def report(out,s):
    def line(x):
        return (f'{x["id"]:03d} | {x["source"]} | {x["retention"]} {x["retainedPct"]}% | {x["bank"]} | {x["choice"]} | '
            f'400~500 {x["fifth400to500"]} | 400 이상 {x["fifth400plus"]} | 200 미만 {x["below200"]} | '
            f'1등 {x["jackpot"]} | 242번 1등 보존 {x["kept242"]} | 동시 400~500 {x["jointBand"]} | '
            f'동시 400 이상 {x["joint400plus"]} | 2등 {x["second"]} | 3등 {x["third"]}')
    lines=["로또 원본 12,000개 · 800개 케이스 비교",
        "1001~1250회. 각 회차 직전까지만 사용. 대괄호는 혼합하지 않은 기준·추가 A·추가 B 시드별 값.",
        "독립 추첨 회차 수 250회. 이미 탐색한 회차의 원본 성과이며 최종 추천 10게임은 범위 밖.",
        "5등은 정확히 본번호 3개. 동시는 같은 회차·같은 시드의 한 원본에서 1등과 5등 조건을 함께 만족한 건.",
        "입력 원본 두 개에 유지 기준 네 개·유지율 다섯 개·보충 원천 네 개·보충 선택 기준 다섯 개를 조합.",""]
    for name,k in (("현재 앱 방식","app"),("이전 52번","case52"),("이전 242번","case242"),("이전 51번","case51")):
        lines.extend([name,str(s[k]),""])
    for name,key in [
        ("1등·5등 400~500개 동시",lambda m:(sum(m["jointBand"]),m["kept242"],sum(m["jackpot"]),sum(m["fifth400plus"]))),
        ("1등 횟수",lambda m:(sum(m["jackpot"]),m["kept242"],sum(m["jointBand"]),sum(m["fifth400plus"]))),
        ("242번 1등 보존 후 5등 400개 이상",lambda m:(m["kept242"],sum(m["fifth400plus"]),sum(m["jointBand"]))),
        ("5등 400개 이상",lambda m:(sum(m["fifth400plus"]),m["kept242"])),
        ("5등 400~500개",lambda m:(sum(m["fifth400to500"]),m["kept242"]))]:
        lines+= [name,*map(line,sorted(s["cases"],key=key,reverse=True)[:5]),""]
    lines+=["전체 800개 케이스",*map(line,s["cases"])]
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    reference=json.loads((REF/"summary.json").read_text())
    old_plan=json.loads((REF/"plan.json").read_text())
    assert reference["status"]=="complete" and sha(REF/"source.zip")==old_plan["sourceSha256"]
    for path in reference_paths:
        manifest=json.loads((path/"summary.json").read_text())
        assert manifest["status"]=="complete" and [sha(path/f"seed-{s}.jsonl") for s in range(3)]==manifest["seedLogHashes"]
    refs,manifest=third["inputs"]()
    with zipfile.ZipFile(REF/"source.zip") as z:
        for n in ("sources.hpp","bands.hpp","second_driver.cpp","third_driver.cpp"):
            (tmp/n).write_bytes(z.read(n))
        previous=z.read("driver.cpp").decode()
        assert previous.count("int main() {")==1
        (tmp/"fourth_driver.cpp").write_text(previous.replace("int main() {","int fourth_driver_main() {"))
    exe=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(exe)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for f in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(f,f.name)
    save(out/"plan.json",{"draws":[1001,1250],"cutoff":"T-1","seedSalts":salts,
        "sourceSha256":sha(out/"source.zip"),"binarySha256":sha(exe),"inputSha256":manifest["inputSha256"],
        "referenceHashes":{p.name:sha(p/"summary.json") for p in reference_paths},
        "cases":[dict(id=i+1,source=src,retention=r,retainedPct=rate,bank=b,choice=c) for i,(src,r,rate,b,c) in enumerate(cases)],
        "design":"Restore prior raw candidates exactly; build donor banks and choose from a bounded outcome-blind sample, preserving distinct complete games. Verify 800 unordered sets per draw/seed and hash each ordered pool before target release.",
        "metrics":"Historical fifth exact band, at least 400 and under 200, 1st/2nd/3rd counts, prior 1st retention, simultaneous first with exact band or at least 400. Changes across halves are descriptive."})
    with ProcessPoolExecutor(max_workers=3) as pool:
        work=[pool.submit(grade_seed,s,exe,out,refs) for s in range(3)]
        logs=[f.result() for f in work]
    with ExitStack() as stack:
        files=[stack.enter_context(path.open()) for path in logs]
        rows=[[json.loads(line) for line in entries] for entries in zip(*files,strict=True)]
    assert len(rows)==250 and all([r["draw"] for r in g]==[i]*3 for i,g in enumerate(rows,1001))
    summary=analyze(rows)
    for k in ("fifth400to500","fifth400plus","below200","jackpot","jointBand","joint400plus"):
        assert summary["app"][k]==reference["baseline"][k]
        assert summary["case52"][k]==reference["case52"][k]
        assert summary["case242"][k]==reference["cases"][241][k]
    summary.update(status="complete",rawCases=800,seedCount=3,distinctDraws=250,independentlyCheckedFullPools=1600,
        uniqueUnorderedPoolsPerRoundSeed=800,variantTicketsGraded=7200000000,seedLogHashes=[sha(path) for path in logs])
    save(out/"summary.json",summary)
    report(out,summary)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-fifth-") as temp:
        try:
            run(out,Path(temp))
        except BaseException as error:
            save(out/"failure.json",{"status":"incomplete","error":repr(error)})
            raise
