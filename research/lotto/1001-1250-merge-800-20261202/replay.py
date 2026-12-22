"""Compare 800 raw pools constructed from intersections and exclusive tickets."""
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
FIFTH=ROOT.parent/"1001-1250-fifth-fifth-20261202"
REF=FIFTH/"run-20261202T134110Z-047e2d0d"
prior=runpy.run_path(str(FIFTH/"replay.py"))
third=prior["third"]
base,engine,salts,sha,save,start,send,mask,stats=(prior[k] for k in
    ("base","engine","salts","sha","save","start","send","mask","stats"))
reference_paths=(*prior["reference_paths"],REF)
pairs=("242번+248번","242번+51번","248번+52번","242번+앱 원본")
shared_rates=(80,90,95,98,100)
exclusive_rates=((90,5),(72,23),(50,45),(25,70))
banks=("균등","공통 조합 번호 1개 교체","양쪽 전용 조합 번호 섞기",
       "기존 여섯 원본에서 가져오기","핵심 12·15개 기준 보충")
selection=("무작위","5등 목표·낮은 회차 보정")
cases=[(pair,share,a,b,bank,method) for pair in pairs for share in shared_rates
       for a,b in exclusive_rates for bank in banks for method in selection]


def grade_seed(rep,exe,out,refs):
    checked=set()
    path=out/f"seed-{rep}.jsonl"
    with ExitStack() as stack:
        proc=start(stack,[exe])
        streams=[stack.enter_context((p/f"seed-{rep}.jsonl").open()) for p in reference_paths]
        log=stack.enter_context(path.open("x"))
        for ref,second_line,third_line,fourth_line,app_line,fifth_line in zip(refs,*streams,strict=True):
            draw=ref["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(proc," ".join(map(str,(draw,rep,seed,*ref["panels"],*ref["recent"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(draw),str(rep)]
            second_row,third_row,fourth_row,app_row=map(json.loads,(second_line,third_line,fourth_line,app_line))
            assert all(r["draw"]==draw and r["historyThrough"]==draw-1 and r["rep"]==rep
                       for r in (second_row,third_row,fourth_row,app_row))
            fifth_row=json.loads(fifth_line)
            assert fifth_row["draw"]==draw and fifth_row["rep"]==rep and fifth_row["historyThrough"]==draw-1
            records=(app_row["sources"]["hedge"]["cases"]["40_fair"],third_row["cases"][51],
                {"hash":fourth_row["orderedPoolHashes"][241],"counts":fourth_row["counts"][241]},second_row["cases"][50],
                {"hash":fifth_row["orderedPoolHashes"][247],"counts":fifth_row["counts"][247]})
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
    refs=[counts(lambda r:r["references"][i]) for i in range(5)]
    app,ref52,ref242,ref51,ref248=refs
    def diff(w,z,lo,hi):
        return [sum((lo<=w[s][i][5]<=hi)-(lo<=z[s][i][5]<=hi) for s in range(3)) for i in range(250)]
    results=[]
    for i,(pair,shared,left,right,bank,method) in enumerate(cases):
        series=counts(lambda r:r["counts"][i])
        m=metrics(series)
        events=[]
        for s,g in enumerate(series):
            for t,v in enumerate(g):
                a,b,c=app[s][t],ref242[s][t],ref248[s][t]
                if v[1] or a[1] or b[1] or c[1]:
                    events.append(dict(draw=t+1001,seed=s,first=v[1],appFirst=a[1],first242=b[1],first248=c[1],
                        newFifth=v[5],appFifth=a[5],fifth242=b[5],fifth248=c[5]))
        band=diff(series,ref242,400,500)
        above=diff(series,ref242,400,12000)
        m.update(id=i+1,pair=pair,sharedPct=shared,leftExclusivePct=left,rightExclusivePct=right,bank=bank,choice=method,
            keptApp=sum(e["first"]*e["appFirst"] for e in events),kept242=sum(e["first"]*e["first242"] for e in events),
            kept248=sum(e["first"]*e["first248"] for e in events),events=events,
            gainBandVs242=sum(band),gain400plusVs242=sum(above),
            gainBandVsApp=sum(diff(series,app,400,500)),gain400plusVsApp=sum(diff(series,app,400,12000)),
            gainBandFirst125=sum(band[:125]),gainBandLast125=sum(band[125:]),
            gain400plusFirst125=sum(above[:125]),gain400plusLast125=sum(above[125:]))
        results.append(m)
    return dict(app=metrics(app),case52=metrics(ref52),case242=metrics(ref242),case51=metrics(ref51),
                case248=metrics(ref248),cases=results)


def report(out,s):
    def line(x):
        return (f'{x["id"]:03d} | {x["pair"]} | 공통 {x["sharedPct"]}% | 왼쪽 전용 {x["leftExclusivePct"]}% | '
            f'오른쪽 전용 {x["rightExclusivePct"]}% | {x["bank"]} | {x["choice"]} | '
            f'400~500 {x["fifth400to500"]} | 400 이상 {x["fifth400plus"]} | 200 미만 {x["below200"]} | '
            f'1등 {x["jackpot"]} | 242번 1등 보존 {x["kept242"]} | 248번 1등 보존 {x["kept248"]} | '
            f'동시 400~500 {x["jointBand"]} | 동시 400 이상 {x["joint400plus"]} | '
            f'2등 {x["second"]} | 3등 {x["third"]}')
    lines=["두 로또 원본을 병합한 800개 케이스 비교",
        "1001~1250회. 직전 회차까지의 당첨 자료만 사용. 대괄호는 세 시드 순서.",
        "두 원본의 교집합과 한쪽에만 있는 조합을 분리한 뒤 각 묶음에서 정한 비율을 남김.",
        "보충 후보는 두 원본의 합집합 바깥에서 선택. 5등은 본번호 정확히 3개. 동시는 같은 시드와 회차.",
        "이미 탐색했던 250개 회차의 원본 단계 비교이며 최종 추천 10게임은 범위 밖.",""]
    for name,k in (("현재 앱 방식","app"),("이전 242번","case242"),("이전 248번","case248")):
        lines.extend([name,str(s[k]),""])
    for name,key in [
        ("1등과 5등 400~500개 동시 최다",lambda m:(sum(m["jointBand"]),sum(m["jackpot"]),m["kept248"],sum(m["fifth400plus"]))),
        ("1등 횟수 최다",lambda m:(sum(m["jackpot"]),m["kept248"],sum(m["jointBand"]),sum(m["fifth400plus"]))),
        ("242번 1등 보존 후 5등 400개 이상 최다",lambda m:(m["kept242"],sum(m["fifth400plus"]),sum(m["jointBand"]))),
        ("5등 400개 이상 최다",lambda m:(sum(m["fifth400plus"]),m["kept242"])),
        ("5등 400~500개 최다",lambda m:(sum(m["fifth400to500"]),m["kept242"]))]:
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
        for n in ("sources.hpp","bands.hpp","second_driver.cpp","third_driver.cpp","fourth_driver.cpp"):
            (tmp/n).write_bytes(z.read(n))
        previous=z.read("driver.cpp").decode()
        assert previous.count("int main() {")==1
        (tmp/"fifth_driver.cpp").write_text(previous.replace("int main() {","int fifth_driver_main() {"))
    exe=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(exe)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for f in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(f,f.name)
    save(out/"plan.json",{"draws":[1001,1250],"cutoff":"T-1","seedSalts":salts,
        "sourceSha256":sha(out/"source.zip"),"binarySha256":sha(exe),"inputSha256":manifest["inputSha256"],
        "referenceHashes":{p.name:sha(p/"summary.json") for p in reference_paths},
        "cases":[dict(id=i+1,pair=p,sharedPct=sr,leftExclusivePct=l,rightExclusivePct=r,bank=b,choice=c)
                 for i,(p,sr,l,r,b,c) in enumerate(cases)],
        "design":"Restore prior comparison pools by hash. Partition each pair into intersection and two exclusive sets; take seeded prefixes by quota; fill strictly outside the union. Commit all pools before receiving actual targets.",
        "metrics":"Fifth exact band, 400 and above, under 200, first/second/third, prior jackpots retained and same-pool joint metrics. Prior-used historical range; splits descriptive."})
    with ProcessPoolExecutor(max_workers=3) as pool:
        work=[pool.submit(grade_seed,s,exe,out,refs) for s in range(3)]
        logs=[f.result() for f in work]
    with ExitStack() as stack:
        files=[stack.enter_context(path.open()) for path in logs]
        rows=[[json.loads(line) for line in entries] for entries in zip(*files,strict=True)]
    assert len(rows)==250 and all([r["draw"] for r in g]==[i]*3 for i,g in enumerate(rows,1001))
    summary=analyze(rows)
    for k in ("fifth400to500","fifth400plus","below200","jackpot","jointBand","joint400plus"):
        for baseline in ("app","case52","case242","case51"):
            assert summary[baseline][k]==reference[baseline][k]
        assert summary["case248"][k]==reference["cases"][247][k]
    summary.update(status="complete",rawCases=800,seedCount=3,distinctDraws=250,independentlyCheckedFullPools=1600,
        uniqueUnorderedPoolsPerRoundSeed=800,variantTicketsGraded=7200000000,seedLogHashes=[sha(path) for path in logs])
    save(out/"summary.json",summary)
    report(out,summary)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-merge-") as temp:
        try:
            run(out,Path(temp))
        except BaseException as error:
            save(out/"failure.json",{"status":"incomplete","error":repr(error)})
            raise
