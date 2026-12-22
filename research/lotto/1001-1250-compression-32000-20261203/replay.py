"""Forward-only replay of 32,000 staged compression configurations on ten fixed pools."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import gzip
import json
import runpy
import subprocess
import tempfile
import traceback
import zipfile

import numpy as np

ROOT=Path(__file__).resolve().parent
OLDER=ROOT.parent/"1001-1250-two-stage-10000-20261203"
REF=OLDER/"run-20261203T122455Z-d61bf457"
old=runpy.run_path(str(OLDER/"replay.py"))
base,engine,salts,sha,save,start,send,mask,grade_final=(old[k] for k in
    ("base","engine","salts","sha","save","start","send","mask","grade_final"))
sources=old["sources"]
rankings=old["rankings"]
scopes=("34번 전후의 연속 순위","34번 주변과 원거리 순위 혼합","두 순위에서 교차 추출","전체 점수 10구간에서 추출",
        "핵심 개수·번호 합계 구간","원본 간 공통 횟수 구간","세 번호대 구성별 구간","전체 순위를 일정 간격으로 순환")
first_sizes=(40,52,64,76,88,100,112,124)
middle_sizes=(14,16,18,20,24,28,32,36)
starts=(880,960,1000,1016,1040,1064,1120,1240)
selectors=("앞부분+후순위 표본·반복 세 번호 최소화","앞부분+후순위 표본·순위와 번호쌍 혼합",
    "네 구간 압축·최대 겹침 최소화","네 구간 압축·반복 번호쌍 최소화",
    "등간격 압축·새 번호 우선","등간격 압축·앞 3게임 고정 후 분산",
    "드문 번호 압축·번호쌍과 겹침 최소화","드문 번호 압축·후순위 2게임 포함",
    "자주 쓰인 번호 압축·무작위 최종 선택","자주 쓰인 번호 압축·한 게임과 최대 겹침 제한")
cases=[(s,r,c,k,p) for s in sources for r in rankings for c in scopes for k in range(8) for p in selectors]
per_source=3200


def run_seed(rep,binary,out,refs):
    complete_audits=set()
    destination=out/f"seed-{rep}.jsonl.gz"
    with ExitStack() as stack:
        proc=start(stack,[binary])
        past_run=stack.enter_context(gzip.open(REF/f"seed-{rep}.jsonl.gz","rt"))
        result=stack.enter_context(gzip.open(destination,"xt",compresslevel=2))
        for ref,old_line in zip(refs,past_run,strict=True):
            draw=ref["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(proc," ".join(map(str,(draw,rep,seed,*ref["panels"],*ref["past"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(draw),str(rep)]
            prior=json.loads(old_line)
            assert prior["draw"]==draw and prior["rep"]==rep and prior["historyThrough"]==draw-1
            hashes=[proc.stdout.readline().strip() for _ in sources]
            assert hashes==prior["rawHashes"]
            commitment,unique=proc.stdout.readline().split()
            assert len(commitment)==64 and 0<int(unique)<=len(cases)
            winning=ref["winning"]
            main,bonus=mask(winning[:6]),mask(winning[6:])
            send(proc,f"{draw} {main} {bonus}\n")
            raw=[base["line"](proc,6) for _ in sources]
            assert raw==prior["raw"]
            control=base["line"](proc,2)
            assert control==[prior["baseline34"],prior["counts"][4892]], (draw,rep,control)
            packed=[v for _ in sources for v in base["line"](proc,per_source)]
            assert len(packed)==len(cases)
            witness_count=base["line"](proc,1)[0]
            witnesses=[]
            for _ in range(witness_count):
                i,len_first,len_second,*games=map(int,proc.stdout.readline().split())
                config=cases[i][3]
                assert len_first==first_sizes[config] and len_second==middle_sizes[config]
                assert len(games)==len_first+len_second+10
                first=games[:len_first]
                middle=games[len_first:len_first+len_second]
                final=games[-10:]
                assert len(set(first))==len_first and len(set(middle))==len_second and len(set(final))==10
                assert set(final).issubset(middle) and set(middle).issubset(first)
                assert all(m.bit_count()==6 and m.bit_length()<=45 for m in first)
                independently_graded=grade_final(final,winning)[1:]
                assert independently_graded==old["grades"](packed[i])
                assert packed[i]%4==2*int(main in first)+int(main in middle)
                if i%3==rep and (37*i+17+rep*23)%250==draw-1001:
                    complete_audits.add(i)
                if sum(independently_graded[:3]):
                    top=[]
                    for m in final:
                        rank=grade_final([m],winning).index(1)
                        if 1<=rank<=3:
                            top.append(dict(rank=rank,numbers=[n for n in range(1,46) if m>>(n-1)&1],
                                initialPosition=first.index(m)+1,middlePosition=middle.index(m)+1,finalPosition=final.index(m)+1))
                    witnesses.append(dict(id=i+1,top=top))
            result.write(json.dumps(dict(draw=draw,rep=rep,historyThrough=draw-1,raw=raw,rawHashes=hashes,
                commitment=commitment,uniqueFinalTen=int(unique),controls=control,
                outcomes=packed,witnesses=witnesses),separators=(",",":"))+"\n")
            if rep==0 and draw%25==0:
                result.flush()
                print(f"기준 시드 {draw}회차까지 32,000개 압축 케이스 채점",flush=True)
        proc.stdin.close()
        assert proc.wait()==0 and len(complete_audits)==sum(i%3==rep for i in range(len(cases)))
    return destination


def summarize(paths):
    n=len(cases)
    rank_totals=np.zeros((n,3,5),dtype=np.int32)
    stage_totals=np.zeros((n,2),dtype=np.int32)
    rank_by_half=np.zeros((n,2,5),dtype=np.int32)
    winning_draws=np.zeros(n,dtype=np.int32)
    jackpot_draws=np.zeros(n,dtype=np.int32)
    raw_totals=np.zeros((10,3,5),dtype=np.int32)
    raw_distinct=np.zeros(10,dtype=np.int32)
    control_totals=np.zeros((2,3,5),dtype=np.int32)
    control_halves=np.zeros((2,2,5),dtype=np.int32)
    control_early=([0,0],[0,0])
    control_events=([],[])
    witness_events={}
    final_unique=[]
    commitments=set()
    powers=np.array([1,11,121,1331,14641],dtype=np.int32)
    last=1000
    with ExitStack() as stack:
        streams=[stack.enter_context(gzip.open(p,"rt")) for p in paths]
        for draw,lines in enumerate(zip(*streams,strict=True),1001):
            last=draw
            rows=[json.loads(line) for line in lines]
            assert [r["rep"] for r in rows]==[0,1,2] and all(r["draw"]==draw and r["historyThrough"]==draw-1 for r in rows)
            half=int(draw>1125)
            raw=np.array([r["raw"] for r in rows],dtype=np.int32)[:,:,1:]
            raw_totals+=raw.transpose(1,0,2)
            raw_distinct+=(raw[:,:,0]>0).any(axis=0)
            for rep,r in enumerate(rows):
                final_unique.append(r["uniqueFinalTen"])
                commitments.add(r["commitment"])
                v34,v4893=r["controls"]
                selectors=(old["old"]["unpack"](v34),old["grades"](v4893))
                control_early[0][0]+=v34&1
                control_early[1][0]+=v4893>>1&1
                control_early[1][1]+=v4893&1
                for j,grades in enumerate(selectors):
                    control_totals[j,rep]+=grades
                    control_halves[j,half]+=grades
                    if grades[0]:control_events[j].append(dict(draw=draw,seed=rep))
                for w in r["witnesses"]:
                    witness_events.setdefault(w["id"],[]).append(dict(draw=draw,seed=rep,top=w["top"]))
            encoded=np.array([r["outcomes"] for r in rows],dtype=np.int32)
            assert encoded.shape==(3,n)
            grades=(encoded[:,:,None]//4//powers)%11
            first=encoded>>1&1
            middle=encoded&1
            raw_first=np.repeat(raw[:,:,0],per_source,axis=1)
            assert (grades.sum(axis=2)<=10).all() and (grades[:,:,0]<=middle).all()
            assert (middle<=first).all() and (first<=raw_first).all()
            rank_totals+=grades.transpose(1,0,2)
            rank_by_half[:,half]+=grades.sum(axis=0)
            stage_totals[:,0]+=first.sum(axis=0)
            stage_totals[:,1]+=middle.sum(axis=0)
            winning_draws+=(grades>0).any(axis=(0,2))
            jackpot_draws+=(grades[:,:,0]>0).any(axis=0)
    assert last==1250 and len(commitments)==750
    raw_by_case=raw_totals.sum(axis=1)
    references={s:dict(rawRankCounts=raw_by_case[i].tolist(),rawMeanFifthOrBetter=float(raw_by_case[i].sum()/750),
        rawMeanBySeed=(raw_totals[i].sum(axis=1)/250).tolist(),rawFirstDistinctDraws=int(raw_distinct[i]))
        for i,s in enumerate(sources)}
    controls={name:dict(source=s,initialFirst=control_early[i][0],middleFirst=control_early[i][1] if i else None,
        finalRankCounts=control_totals[i].sum(axis=0).tolist(),finalCountsByHalf=control_halves[i].tolist(),
        finalFirstEvents=control_events[i]) for i,(name,s) in enumerate((("기존 34번","759번"),("기존 4893번","1218번")))}
    numbers=rank_totals.sum(axis=1)
    output=[]
    for i,(s,r,scope,k,p) in enumerate(cases):
        finds=witness_events.get(i+1,[])
        totals=numbers[i].tolist()
        assert [sum(t["rank"]==rank for w in finds for t in w["top"]) for rank in range(1,4)]==totals[:3]
        output.append(dict(id=i+1,source=s,ranking=r,scope=scope,configuration=k+1,initialSize=first_sizes[k],
            middleSize=middle_sizes[k],start=starts[k]+1 if scope in scopes[:2] else None,selector=p,
            rawFirst=references[s]["rawRankCounts"][0],rawMeanFifthOrBetter=references[s]["rawMeanFifthOrBetter"],
            initialFirst=int(stage_totals[i,0]),middleFirst=int(stage_totals[i,1]),finalRankCounts=totals,
            finalCountsBySeed=rank_totals[i].tolist(),finalCountsByHalf=rank_by_half[i].tolist(),
            finalWinTotal=sum(totals),finalMeanFifthOrBetter=sum(totals)/750,winningDistinctDraws=int(winning_draws[i]),
            bestFinalRank=next((r+1 for r,v in enumerate(totals) if v),None),finalFirstDistinctDraws=int(jackpot_draws[i]),
            finalTopThreeWitnesses=finds))
    return dict(references=references,priorControls=controls,cases=output,
        distinctUnorderedFinalTenPerDrawSeed=dict(min=min(final_unique),mean=float(np.mean(final_unique)),max=max(final_unique)))


def rank_key(case):
    return case["finalRankCounts"][0],case["finalWinTotal"],case["rawMeanFifthOrBetter"]


def early_key(case):
    early=case["finalCountsByHalf"][0]
    return early[0],sum(early),-case["id"]


def report(out,data):
    def row(x):
        return (f'{x["id"]:05d} | {x["source"]} | {x["ranking"]} | {x["scope"]} 설정 {x["configuration"]} | '
                f'{x["initialSize"]}→{x["middleSize"]}→10개 | {x["selector"]} | 원본 평균 {x["rawMeanFifthOrBetter"]:.3f} | '
                f'1등 원본 {x["rawFirst"]}→첫 압축 {x["initialFirst"]}→중간 {x["middleFirst"]}→최종 {x["finalRankCounts"][0]} | '
                f'최종 1~5등 {x["finalRankCounts"]} | 최종 당첨 합계 {x["finalWinTotal"]}')
    lines=["32,000개 로또 압축 설정 실험",
        "1001~1250회. 각 추첨 직전까지만 사용. 세 시드는 같은 250회에서 반복했다.",
        "원본 10종 × 순위 신호 5개 × 첫 압축 범위 8개 × 크기·시작 위치 설정 8개 × 중간·최종 선택 10개.",
        "전체 5등 이상 평균은 원본 12,000게임의 1~5등 합계를 회차 단위로 평균.",
        "순위는 최종 1등, 최종 5등 이상 합계, 원본 5등 이상 평균 순이다. 선택과 평가는 같은 과거 구간을 재사용했다.",
        "전반·후반 비교는 내부 점검으로 기록했다.","", "원본"]
    for key,value in data["references"].items():
        lines.append(f'{key} | 원본 1등 {value["rawRankCounts"][0]} | 회차당 평균 5등 이상 {value["rawMeanFifthOrBetter"]:.3f}게임')
    lines+=["","기존 비교 기준"]
    for name,v in data["priorControls"].items():
        lines.append(f'{name} | {v["source"]} | 최종 1~5등 {v["finalRankCounts"]}')
    for title,predicate,key in (
            ("최종 1등 및 당첨 합계",lambda x:True,rank_key),
            ("759번만 비교",lambda x:x["source"]=="759번",rank_key),
            ("최종 1등과 원본 평균을 함께 봄",lambda x:x["finalRankCounts"][0]>0,
             lambda x:(x["rawMeanFifthOrBetter"],x["finalRankCounts"][0],x["finalWinTotal"])),
            ("최종 당첨 합계",lambda x:True,lambda x:(x["finalWinTotal"],x["finalRankCounts"][0]))):
        lines.extend(["",title,*map(row,sorted(filter(predicate,data["cases"]),key=key,reverse=True)[:10])])
    early=max(data["cases"],key=early_key)
    lines+=["","전반 125회 기준으로 고른 방식",row(early),
            f'전반 최종 1~5등 {early["finalCountsByHalf"][0]}, 후반 {early["finalCountsByHalf"][1]}']
    lines+=["","전체 32,000개 케이스",*map(row,data["cases"])]
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    reference=json.loads((REF/"summary.json").read_text())
    assert reference["status"]=="complete" and [sha(REF/f"seed-{r}.jsonl.gz") for r in range(3)]==reference["seedLogHashes"]
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    refs,manifest=old["old"]["old"]["prior"]["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for r in refs:
        t=r["draw"]
        r["past"]=draws[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(REF/"source.zip") as z:
        for name in z.namelist():
            if name not in ("driver.cpp","replay.py") and name.endswith((".cpp",".hpp")):
                (tmp/name).write_bytes(z.read(name))
        driver=z.read("driver.cpp").decode()
        assert driver.count("int main() {")==1
        (tmp/"two_stage_driver.cpp").write_text(driver.replace("int main() {","int stage_10000_main() {"))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for source in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(source,source.name)
    save(out/"plan.json",dict(draws=[1001,1250],cutoff="T-1",seeds=salts,inputSha256=manifest["inputSha256"],
        sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),parentSourceSummary=sha(REF/"summary.json"),
        settings="10 fixed raw pools x 5 scores x 8 initial structures x 8 sizes/offsets x 10 staged selectors",
        rankOrder=["final first count","final grade 1-5 sum","source's average grades 1-5"],
        chronological="Same historical window as previous studies; describe 1001-1125 and 1126-1250 separately, including result of selecting on first half.",
        validation="All raw hashes and grades, exact grade and intermediate record of prior 34 and 4893 for each draw and seed. Independently grade 32,000 complete case samples and every final grade <=3. Hash all candidate sets before actual numbers.",
        cases=[dict(id=i+1,source=s,rank=r,scope=c,configuration=k+1,initialSize=first_sizes[k],middleSize=middle_sizes[k],selector=p)
               for i,(s,r,c,k,p) in enumerate(cases)]))
    with ProcessPoolExecutor(max_workers=3) as workers:
        futures=[workers.submit(run_seed,rep,binary,out,refs) for rep in range(3)]
        log=[f.result() for f in futures]
    data=summarize(log)
    for name in sources:
        assert data["references"][name]["rawRankCounts"]==reference["references"][name]["rawRankCounts"]
    assert data["priorControls"]["기존 34번"]["finalRankCounts"]==reference["previous34"]["finalRankCounts"]
    assert data["priorControls"]["기존 4893번"]["finalRankCounts"]==reference["cases"][4892]["finalRankCounts"]
    data.update(status="complete",compressionCases=32000,rawPoolKinds=10,distinctDraws=250,seedCount=3,
        numpyVersion=np.__version__,independentlyCheckedFinalTen=32000,finalTenInstances=24000000,
        finalTicketsGraded=240000000,seedLogHashes=[sha(p) for p in log])
    save(out/"summary.json",data)
    report(out,data)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-large-32000-") as tmp:
        try:
            run(out,Path(tmp))
        except BaseException:
            save(out/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
