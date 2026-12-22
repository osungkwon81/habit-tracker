"""Compare 10,000 fixed staged compression configurations without looking at the target draw."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from uuid import uuid4
import gzip
import json
import runpy
import subprocess
import tempfile
import traceback
import zipfile

ROOT=Path(__file__).resolve().parent
OLDER=ROOT.parent/"1001-1250-compression-8000-20261203"
REF=OLDER/"run-20261203T115942Z-6af17522"
old=runpy.run_path(str(OLDER/"replay.py"))
base,engine,salts,sha,save,start,send,mask,grade_final=(old[k] for k in
    ("base","engine","salts","sha","save","start","send","mask","grade_final"))
PREQ=old["old"]["REF"]
sources=(*old["sources"],"242번","880번")
rankings=old["rankings"]
scopes=("34번 주변 단일 구간","34번 주변과 원거리 두 구간","점수 순위 8구간 표본",
        "두 점수 순서에서 번갈아 추출","핵심 번호 개수와 번호 합계별 표본")
first_sizes=(64,72,80,96,112,128,144,160)
second_sizes=(20,24,24,28,32,32,36,40)
starts=(960,1000,1020,1040,1060,1100,1160,1200)
selectors=("앞쪽 압축 후 반복 세 번호 최소화","번호쌍 압축 후 반복 세 번호 최소화",
           "두 구간 압축 후 최대 번호 겹침 최소화","미사용 번호 압축 후 반복 번호쌍 최소화",
           "세 구간 압축 후 반복 세 번호·번호쌍 최소화")
cases=[(s,r,c,i,p) for s in sources for r in rankings for c in scopes for i in range(8) for p in selectors]


def grades(packed):
    encoded=packed//4
    counts=[]
    for _ in range(5):
        encoded,n=divmod(encoded,11)
        counts.append(n)
    assert not encoded and sum(counts)<=10
    return counts


def one_seed(rep,binary,out,refs):
    audited=set()
    output=out/f"seed-{rep}.jsonl.gz"
    with ExitStack() as stack:
        proc=start(stack,[binary])
        archive=stack.enter_context(gzip.open(REF/f"seed-{rep}.jsonl.gz","rt"))
        prior=stack.enter_context((PREQ/f"seed-{rep}.jsonl").open())
        log=stack.enter_context(gzip.open(output,"xt",compresslevel=3))
        for r,line,prior_line in zip(refs,archive,prior,strict=True):
            draw=r["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(proc," ".join(map(str,(draw,rep,seed,*r["panels"],*r["past"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(draw),str(rep)]
            last,extra=map(json.loads,(line,prior_line))
            assert all(p["draw"]==draw and p["rep"]==rep and p["historyThrough"]==draw-1 for p in (last,extra))
            hashes=[proc.stdout.readline().strip() for _ in sources]
            assert len(set(hashes))==10 and all(len(h)==64 for h in hashes)
            assert hashes[:8]==last["rawHashes"] and hashes[9]==extra["orderedPoolHashes"][879]
            frozen=proc.stdout.readline().split()
            assert len(frozen)==3 and len(frozen[0])==len(frozen[1])==64 and 0<int(frozen[2])<=10000
            winning=r["winning"]
            main,bonus=mask(winning[:6]),mask(winning[6:])
            send(proc,f"{draw} {main} {bonus}\n")
            reference=[base["line"](proc,6) for _ in sources]
            assert reference[:9]==[*last["raw"],extra["references"][1]]
            assert reference[9][1:]==extra["counts"][879][1:] and sum(reference[9])==12000
            old34=base["line"](proc,1)[0]
            assert old34==last["counts"][33],(draw,rep,old34,last["counts"][33])
            packed=[value for _ in sources for value in base["line"](proc,1000)]
            assert len(packed)==len(cases)
            witness_count=base["line"](proc,1)[0]
            witnesses=[]
            for _ in range(witness_count):
                i,len1,len2,*combined=map(int,proc.stdout.readline().split())
                config=cases[i][3]
                assert len1==first_sizes[config] and len2==second_sizes[config] and len(combined)==len1+len2+10
                first=combined[:len1]
                second=combined[len1:len1+len2]
                final=combined[len1+len2:]
                assert len(set(first))==len1 and len(set(second))==len2 and len(set(final))==10
                assert all(m.bit_count()==6 and m.bit_length()<=45 for m in first)
                assert set(final).issubset(second) and set(second).issubset(first)
                assert grade_final(final,winning)[1:]==grades(packed[i])
                assert packed[i]%4==2*int(main in first)+int(main in second)
                if i%3==rep and (37*i+17+rep*23)%250==draw-1001:
                    audited.add(i)
                if sum(grades(packed[i])[:3]):
                    top=[]
                    for m in final:
                        rank=grade_final([m],winning).index(1)
                        if 1<=rank<=3:
                            top.append(dict(rank=rank,numbers=[b for b in range(1,46) if m>>(b-1)&1]))
                    witnesses.append(dict(id=i+1,top=top))
            log.write(json.dumps(dict(draw=draw,rep=rep,historyThrough=draw-1,raw=reference,rawHashes=hashes,
                baseline34=old34,baseline34Hash=frozen[0],commitment=frozen[1],uniqueFinalTen=int(frozen[2]),counts=packed,
                witnesses=witnesses),separators=(",",":"))+"\n")
            if rep==0 and draw%25==0:
                log.flush()
                print(f"기준 시드 {draw}회차까지 1만 개 압축 방식 채점",flush=True)
        proc.stdin.close()
        assert proc.wait()==0 and len(audited)==sum(i%3==rep for i in range(len(cases)))
    return output


def summarize(paths):
    count=len(cases)
    raw=[[0]*5 for _ in sources]
    raw_seeds=[[0]*3 for _ in sources]
    raw_first=[set() for _ in sources]
    raw_first_pairs=[[] for _ in sources]
    previous=[0]*5
    previous_short=0
    previous_events=[]
    initially=[0]*count
    intermediate=[0]*count
    totals=[[0]*5 for _ in cases]
    total_seed=[[0]*3 for _ in cases]
    winner_draws=[0]*count
    first_draws=[0]*count
    stage1_draws=[0]*count
    stage2_draws=[0]*count
    witness_events={}
    unique=[]
    seen=set()
    cache={}
    last=1000
    with ExitStack() as stack:
        f=[stack.enter_context(gzip.open(p,"rt")) for p in paths]
        for draw,rows in enumerate(zip(*f,strict=True),1001):
            last=draw
            group=[json.loads(line) for line in rows]
            assert [p["rep"] for p in group]==[0,1,2] and all(p["draw"]==draw and p["historyThrough"]==draw-1 for p in group)
            for rep,r in enumerate(group):
                unique.append(r["uniqueFinalTen"])
                seen.add(r["commitment"])
                for j,v in enumerate(r["raw"]):
                    for i,n in enumerate(v[1:]):
                        raw[j][i]+=n
                    raw_seeds[j][rep]+=sum(v[1:])
                    if v[1]:
                        raw_first[j].add(draw)
                        raw_first_pairs[j].append(dict(draw=draw,seed=rep,fifth=v[5]))
                pg=old["unpack"](r["baseline34"])
                previous_short+=r["baseline34"]&1
                for i,n in enumerate(pg):
                    previous[i]+=n
                if pg[0]:
                    previous_events.append(dict(draw=draw,seed=rep))
                for w in r["witnesses"]:
                    witness_events.setdefault(w["id"],[]).append(dict(draw=draw,seed=rep,top=w["top"]))
            for i,triples in enumerate(zip(*(r["counts"] for r in group),strict=True)):
                source=i//1000
                any_win=False
                any_first=False
                any_1,any_2=False,False
                for rep,x in enumerate(triples):
                    if x not in cache:cache[x]=grades(x)
                    final=cache[x]
                    rank1=final[0]
                    hit1=x>>1&1
                    hit2=x&1
                    assert rank1<=hit2<=hit1<=group[rep]["raw"][source][1]
                    initially[i]+=hit1
                    intermediate[i]+=hit2
                    any_1|=bool(hit1)
                    any_2|=bool(hit2)
                    n=sum(final)
                    any_win|=n>0
                    any_first|=rank1>0
                    total_seed[i][rep]+=n
                    for rank,k in enumerate(final):
                        totals[i][rank]+=k
                first_draws[i]+=any_first
                stage1_draws[i]+=any_1
                stage2_draws[i]+=any_2
                winner_draws[i]+=any_win
    assert last==1250 and len(seen)==750
    source_results={s:dict(rawRankCounts=raw[i],rawFirstDistinctDraws=len(raw_first[i]),
        rawFirstEvents=raw_first_pairs[i],rawMeanFifthOrBetter=sum(raw[i])/750,
        rawMeanBySeed=[k/250 for k in raw_seeds[i]]) for i,s in enumerate(sources)}
    result=[]
    for i,(s,r,scope,c,method) in enumerate(cases):
        witness=witness_events.get(i+1,[])
        assert [sum(top["rank"]==rank for w in witness for top in w["top"]) for rank in range(1,4)]==totals[i][:3]
        result.append(dict(id=i+1,source=s,ranking=r,scope=scope,initialSize=first_sizes[c],middleSize=second_sizes[c],
            startsAt=starts[c]+1 if scope in scopes[:2] else None,configuration=c+1,selector=method,
            rawFirst=source_results[s]["rawRankCounts"][0],rawMeanFifthOrBetter=source_results[s]["rawMeanFifthOrBetter"],
            initialFirst=initially[i],middleFirst=intermediate[i],finalRankCounts=totals[i],finalFirstDistinctDraws=first_draws[i],
            initialFirstDistinctDraws=stage1_draws[i],middleFirstDistinctDraws=stage2_draws[i],finalWinningDistinctDraws=winner_draws[i],
            finalMeanFifthOrBetter=sum(totals[i])/750,finalMeansBySeed=[k/250 for k in total_seed[i]],
            bestFinalRank=next((r+1 for r,n in enumerate(totals[i]) if n),None),finalTopThreeWitnesses=witness))
    return dict(references=source_results,cases=result,previous34=dict(shortlistFirst=previous_short,finalRankCounts=previous,
        firstEvents=previous_events),distinctUnorderedFinalTenPerDrawSeed=dict(min=min(unique),mean=mean(unique),max=max(unique)))


def report(out,data):
    def line(x):
        return (f'{x["id"]:05d} | {x["source"]} | {x["ranking"]} | {x["scope"]} | 설정 {x["configuration"]} | '
                f'{x["initialSize"]}→{x["middleSize"]}→10개 | {x["selector"]} | 원본 평균 {x["rawMeanFifthOrBetter"]:.3f} | '
                f'1등 원본 {x["rawFirst"]}→첫 압축 {x["initialFirst"]}→중간 {x["middleFirst"]}→최종 {x["finalRankCounts"][0]} | '
                f'최종 1~5등 {x["finalRankCounts"]}')
    def primary(x):
        return (x["finalRankCounts"][0],sum(x["finalRankCounts"]),x["rawMeanFifthOrBetter"])
    lines=["로또 10,000개 압축 케이스 실험",
        "1001~1250회에서 각 직전 회차까지의 자료로 원본·압축·최종 10게임을 고정한다.",
        "원본 12,000게임 10종마다 순위 5종과 압축 구조 5종, 크기와 시작 위치 8가지, 두 단계 선택법 5종을 적용한다.",
        "원본 평균은 1~5등 게임을 합산한 회차당 평균이다. 같은 원본은 압축 설정과 관계없이 같은 평균을 가진다.",
        "세 시드는 동일한 250회 추첨을 반복했다. 등수는 세 시드를 합산했다. 과거 탐색 성과다.",
        "", "원본 비교"]
    for name,x in data["references"].items():
        lines.append(f'{name} | 1등 {x["rawRankCounts"][0]}건 | 회차당 평균 5등 이상 {x["rawMeanFifthOrBetter"]:.3f}게임')
    lines+=["",f'이전 34번 | 원본 759번 | 압축 1등 {data["previous34"]["shortlistFirst"]} | 최종 1~5등 {data["previous34"]["finalRankCounts"]}']
    for title,preference,key in [
        ("최종 1등 및 최종 당첨 합계",lambda x:True,primary),
        ("759번 원본에서 최종 1등 및 당첨 합계",lambda x:x["source"]=="759번",primary),
        ("최종 5등 이상 당첨 합계",lambda x:True,lambda x:(sum(x["finalRankCounts"]),*primary(x))),
        ("중간 압축까지 남은 1등",lambda x:True,lambda x:(x["middleFirst"],*primary(x)))]:
        lines.extend(["",title,*map(line,sorted(filter(preference,data["cases"]),key=key,reverse=True)[:10])])
    lines+=["","전체 10,000개 케이스",*map(line,data["cases"])]
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    reference={}
    for path in (REF,PREQ):
        value=json.loads((path/"summary.json").read_text())
        suffix=".jsonl.gz" if path==REF else ".jsonl"
        assert value["status"]=="complete" and [sha(path/f"seed-{s}{suffix}") for s in range(3)]==value["seedLogHashes"]
        reference[path.name]=sha(path/"summary.json")
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    refs,manifest=old["old"]["prior"]["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for ref in refs:
        t=ref["draw"]
        ref["past"]=draws[t-313:t-1][::-1]
        assert len(ref["past"])==312 and ref["past"][:52][::-1]==ref["recent"]
    with zipfile.ZipFile(REF/"source.zip") as z:
        for n in z.namelist():
            if n not in ("driver.cpp","replay.py") and n.endswith((".cpp",".hpp")):
                (tmp/n).write_bytes(z.read(n))
        driver=z.read("driver.cpp").decode()
        assert driver.count("int main() {")==1
        (tmp/"compression_driver.cpp").write_text(driver.replace("int main() {","int compression_driver_main() {"))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for path in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(path,path.name)
    save(out/"plan.json",dict(draws=[1001,1250],seedSalts=salts,cutoff="T-1",inputSha256=manifest["inputSha256"],
        sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),referenceHashes=reference,
        design="10 raw pools x 5 scores x 5 initial structures x 8 sizes/offsets x 5 intermediate and final methods. Case 34 replayed as external reference on the same draws and seeds. No target is passed until commitments printed.",
        audit="All raw baselines hash-matched when available and grades always matched. Exact case 34 grade and shortlist trace matched each round/seed. 10,000 complete selection audits and all final top-three events.",
        metrics="Raw avg 5+, raw/first shortlist/intermediate/final jackpot counts, final grade counts and draw-level witnesses.",
        cases=[dict(id=i+1,source=s,ranking=r,scope=c,configuration=k+1,initialSize=first_sizes[k],middleSize=second_sizes[k],selector=p)
               for i,(s,r,c,k,p) in enumerate(cases)]))
    with ProcessPoolExecutor(max_workers=3) as workers:
        futures=[workers.submit(one_seed,rep,binary,out,refs) for rep in range(3)]
        logs=[job.result() for job in futures]
    result=summarize(logs)
    old_data=json.loads((REF/"summary.json").read_text())
    assert result["previous34"]["finalRankCounts"]==old_data["cases"][33]["finalRankCounts"]
    for src in old["sources"]:
        assert result["references"][src]["rawRankCounts"]==old_data["references"][src]["rawRankCounts"]
    result.update(status="complete",compressionCases=10000,rawPoolKinds=10,distinctDraws=250,seedCount=3,
        independentlyCheckedFinalTen=10000,finalTenInstances=7500000,finalTicketsGraded=75000000,seedLogHashes=[sha(p) for p in logs])
    save(out/"summary.json",result)
    report(out,result)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-two-stage-10000-") as temp:
        try:
            run(out,Path(temp))
        except BaseException:
            save(out/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
