"""Replay 80,000 fixed-raw lottery settings on the fraction of draws with any final prize."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import gzip
import hashlib
import json
import runpy
import subprocess
import tempfile
import traceback
import zipfile

import numpy as np

ROOT=Path(__file__).resolve().parent
OLDER=ROOT.parent/"1001-1250-case10-compression-40000-20261206"
ARCHIVE=ROOT.parent/"1001-1250-joint-80000-20261206"/"run-20261206T125451Z-8faab2ba"
old_run=OLDER/"run-20261206T123702Z-b0b4eb52"
prior=runpy.run_path(str(OLDER/"replay.py"))
base,engine,salts,sha,save,start,send,mask,grade_final,decode=(
    prior[k] for k in ("base","engine","salts","sha","save","start","send","mask","grade_final","decode"))
fresh=tuple(int.from_bytes(hashlib.sha256(f"lotto-hit-rounds-80000-20261206-{i}".encode()).digest()[:8],"big") for i in range(3))
assert len(set((*salts,*fresh,*prior["fresh"])))==9
rankings=prior["rankings"]
scopes=("점수 앞부분", "1329 주변 순위", "전체 순위에서 구간 표본", "중간 순위와 다른 점수 교차",
        "핵심 번호 수·합계 구간", "원본 간 공통 횟수별", "세 번호대 구성별", "앞순위와 다른 점수 후반 교차",
        "원본 전역 순환 추출", "상위 2400개를 여러 구간으로 추출")
first_sizes=(36,44,54,66,76,88,104,128,160,192)
middle_sizes=(14,16,18,20,22,24,28,32,40,48)
mid=("앞 순위", "순위 구간별 무작위", "앞뒤 교차", "자주 쓰인 번호", "드문 번호", "빈도 교차", "번호 합계별", "중간 압축 생략")
end=("앞 10개", "균등 무작위", "열 구간별 무작위", "고정 등간격", "시드 이동 등간격", "앞뒤 교차", "앞 5개와 구간별 5개", "서로소 간격 순환",
     "동시 당첨 결과 합 최소·첫 후보", "동시 당첨 결과 합 최소·난수 시작",
     "최대 동시 당첨 억제·첫 후보", "최대 동시 당첨 억제·난수 시작",
     "동시 당첨과 번호 커버리지·첫 후보", "동시 당첨과 번호 커버리지·난수 시작",
     "합계·최대 동시 당첨 교차·첫 후보", "합계·최대 동시 당첨 교차·난수 시작",
     "모의 추첨 커버리지·약 가중", "모의 추첨 커버리지·확률 겹침 강화",
     "모의 추첨 커버리지·강 가중", "모의 추첨 커버리지·강 가중과 확률 겹침 강화")
cases=[(r,s,w,m,f) for r in range(5) for s in range(10) for w in range(10) for m in range(8) for f in range(20)]
assert len(set(cases))==80000
baselines=("3441번","동일 원본 균등 무작위","1329번")


def run_seed(rep,binary,out,refs,ids):
    search=ids is None
    expected=list(range(len(cases))) if search else ids
    audited=set()
    path=out/f'{"search" if search else "repeat"}-{rep}.jsonl.gz'
    with ExitStack() as stack:
        proc=start(stack,[binary])
        send(proc,"0\n" if search else " ".join(map(str,(len(ids),*ids)))+"\n")
        archived=stack.enter_context(gzip.open(ARCHIVE/f"search-{rep}.jsonl.gz","rt")) if search else [None]*len(refs)
        log=stack.enter_context(gzip.open(path,"xt",compresslevel=2))
        locations=None if search else {i:j for j,i in enumerate(ids)}
        for r,old_line in zip(refs,archived,strict=True):
            draw=r["draw"]
            seed=(0x541936faa08b+draw*1000003)^(salts if search else fresh)[rep]
            send(proc," ".join(map(str,(draw,rep,seed,*r["panels"],*r["past"])))+"\n")
            ready=proc.stdout.readline().split()
            assert ready==["READY",str(draw),str(rep)],(draw,rep,ready)
            raw_hash,commit,unique=proc.stdout.readline().split()
            assert len(raw_hash)==len(commit)==64 and 0<int(unique)<=len(expected)
            answer=r["winning"]
            send(proc,f"{draw} {mask(answer[:6])} {mask(answer[6:])}\n")
            values=base["line"](proc,8)
            if old_line:
                old=json.loads(old_line)
                assert (old["draw"],old["seed"])==(draw,rep)
                assert old["rawHashes"][0]==raw_hash and old["bench"][28:33]==values[:5]
                assert [old["bench"][33],old["bench"][17]]==[values[5],values[7]]
            for j in range(3):
                games=base["line"](proc,10)
                assert len(set(games))==10 and all(0<m<1<<45 and m.bit_count()==6 for m in games)
                assert grade_final(games,answer)[1:]==decode(np.array(values[5+j])).tolist()
            scores=base["line"](proc,len(expected))
            checked=set()
            witnesses=[]
            witness_count=base["line"](proc,1)[0]
            for _ in range(witness_count):
                i,*games=base["line"](proc,11)
                assert i not in checked and len(set(games))==10 and all(0<m<1<<45 and m.bit_count()==6 for m in games)
                checked.add(i)
                index=i if search else locations[i]
                count=grade_final(games,answer)[1:]
                assert count==decode(np.array(scores[index])).tolist()
                if not search or (i%3==rep and (i*37+11+rep*23)%250==draw-1001): audited.add(i)
                if sum(count[:3]): witnesses.append([i+1,*count[:3]])
            if not search: assert checked==set(expected)
            log.write(json.dumps(dict(draw=draw,rep=rep,rawHash=raw_hash,commit=commit,unique=int(unique),
                raw=values[:5],controls=values[5:],scores=scores,witnesses=witnesses),separators=(",",":"))+"\n")
            if rep==0 and draw%25==0:
                log.flush()
                print(f'{"80,000개 전체" if search else "새 시드 고정 후보"} {draw}회차까지 완료',flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    expected_count=sum(i%3==rep for i in expected) if search else len(expected)
    assert len(audited)==expected_count
    return path


def summary(paths, ids):
    full=ids is None
    ids=list(range(len(cases))) if full else ids
    n=len(ids)
    rank_counts=np.zeros((n,3,5),dtype=np.int32)
    hit_counts=np.zeros((n,3),dtype=np.int32)
    hits_period=np.zeros((n,2),dtype=np.int32)
    distinct=np.zeros(n,dtype=np.int32)
    first_distinct=np.zeros(n,dtype=np.int32)
    raw=np.zeros((250,3,5),dtype=np.int32)
    references=np.zeros((250,3,3,5),dtype=np.int32)
    repeat=None if full else np.zeros((250,3,n),dtype=bool)
    commitments=set()
    witnesses={}
    unique=[]
    with ExitStack() as stack:
        streams=[stack.enter_context(gzip.open(p,"rt")) for p in paths]
        for step,lines in enumerate(zip(*streams,strict=True)):
            draw=step+1001
            rows=[json.loads(line) for line in lines]
            assert [(x["draw"],x["rep"]) for x in rows]==[(draw,i) for i in range(3)]
            raw[step]=np.array([x["raw"] for x in rows],dtype=np.int32)
            for rep,r in enumerate(rows):
                references[step,rep]=decode(np.array(r["controls"],dtype=np.int32))
                commitments.add(r["commit"]);unique.append(r["unique"])
                for i,a,b,c in r["witnesses"]:
                    witnesses.setdefault(i,[]).append(dict(draw=draw,seed=rep,top=[a,b,c]))
            grades=decode(np.array([x["scores"] for x in rows],dtype=np.int32))
            assert grades.shape==(3,n,5) and (grades.sum(axis=2)<=10).all()
            assert (grades<=raw[step,:,None,:]).all()
            any_prize=(grades>0).any(axis=2)
            rank_counts+=grades.transpose(1,0,2)
            hit_counts+=any_prize.T
            hits_period[:,int(draw>1175)]+=any_prize.sum(axis=0)
            distinct+=any_prize.any(axis=0)
            first_distinct+=(grades[:,:,0]>0).any(axis=0)
            if repeat is not None: repeat[step]=any_prize
    assert len(commitments)==len(unique)==750
    methods={}
    for i,name in enumerate(baselines):
        ref=references[:,:,i]
        won=(ref>0).any(axis=2)
        count=int(won.sum())
        methods[name]=dict(counts=ref.sum(axis=(0,1)).tolist(), hitBatches=count, hitRate=count/750,
            winningDraws=int(won.any(axis=1).sum()), hitsBySeed=won.sum(axis=0).tolist(), earlyHits=int(won[:175].sum()),
            total=int(ref.sum()), firstEvents=[[int(d+1001),int(s)] for d,s in np.argwhere(ref[:,:,0]>0)])
    candidates=[]
    for i,j in enumerate(ids):
        r,s,w,m,f=cases[j]
        final=rank_counts[i].sum(axis=0).tolist()
        found=witnesses.get(j+1,[])
        assert [sum(e["top"][k] for e in found) for k in range(3)]==final[:3]
        hit_count=int(hit_counts[i].sum())
        candidates.append(dict(id=j+1,rank=rankings[r],scope=scopes[s],firstSize=first_sizes[w],
            midPolicy=mid[m],midSize=first_sizes[w] if m==7 else middle_sizes[w],finalPolicy=end[f],
            finalPolicyId=f, counts=final, total=sum(final),hitBatches=hit_count,hitRate=hit_count/750,
            hitsBySeed=hit_counts[i].tolist(),hitsByPeriod=hits_period[i].tolist(),winningDraws=int(distinct[i]),
            firstDistinctDraws=int(first_distinct[i]),top=found))
    return dict(rawAvg=float(raw.sum(axis=2).mean()), rawCounts=raw.sum(axis=(0,1)).tolist(),
        givenBaseline=methods,cases=candidates, unique=dict(min=min(unique),avg=float(np.mean(unique)),max=max(unique))),references,repeat


def score(row):
    return row["hitBatches"],row["winningDraws"],row["total"],row["counts"][0],-row["id"]


def early(row):
    return row["hitsByPeriod"][0],row["hitBatches"],row["total"],-row["id"]


def freeze(data):
    stock=data["cases"]
    ids={}
    for title,items in (
        ("전반 175회 비율 상위",sorted(stock,key=early,reverse=True)[:6]),
        ("전체 250회 비율 상위",sorted(stock,key=score,reverse=True)[:6]),
        ("최종 정책 계열별 전반 상위",[max((x for x in stock if a<=x["finalPolicyId"]<b),key=early)
                                    for a,b in ((0,4),(4,8),(8,12),(12,16),(16,20))]),
        ("전반 대비 새 시드의 최소 기준",[max(stock,key=lambda x:(min(x["hitsBySeed"]),x["hitBatches"],-x["id"]))]),
    ):
        for row in items: ids.setdefault(row["id"],[]).append(title)
    return sorted(ids),ids


def compare(repeated,controls,hits):
    weights=np.random.default_rng(0x4a780615).multinomial(250,np.full(250,1/250),size=30000)
    out=[]
    for c in (0,1):
        ref=(controls[:,:,c]>0).any(axis=2)
        for i,row in enumerate(repeated["cases"]):
            diff=hits[:,:,i].astype(np.int8)-ref
            out.append((c,row["id"],diff.sum(axis=0),diff.mean(axis=1)))
    stats=weights@np.column_stack([q[3] for q in out])/250
    alpha=.05/(2*len(out))
    intervals=np.quantile(stats,[alpha,1-alpha],axis=0).T
    return [dict(baseline=baselines[c],id=id_,hitChange=float(diff.mean()),hitChangeBySeed=seeds.tolist(),
                 adjustedInterval=interval.tolist())
        for (c,id_,seeds,diff),interval in zip(out,intervals,strict=True)]


def line(x):
    return (f'{x["id"]:05d} | {x["rank"]} | {x["scope"]} | 12000→{x["firstSize"]}→{x["midSize"]}→10 | '
            f'{x["midPolicy"]} / {x["finalPolicy"]} | 당첨 {x["hitBatches"]}/750 ({100*x["hitRate"]:.2f}%) | '
            f'당첨이 나온 서로 다른 회차 {x["winningDraws"]}/250 | 5·4·3·2·1등 {x["counts"][::-1]} | 합계 {x["total"]}')


def report(path, search, repeated, paired):
    lines=["10번 원본의 최종 10게임 당첨 회차 비교 80,000개","","1001~1250회, 회차마다 직전 회차까지의 입력만 썼다.",
        "당첨 회차 비율은 회차마다 세 시드의 5등 이상 유무를 먼저 평균하고, 250회의 평균을 낸 값이다. 분모 750은 재생 횟수다.",
        "한 시드라도 당첨이 나온 고유 회차 수를 별도 표기한다. 이는 세 번의 생성 기회에서 본 측정치다.",
        "같은 10번 원본에서 서로 다른 게임 10개를 균등 추출해 무작위 기준으로 사용했다.",
        "공정 무작위 가정의 두 게임 동시 당첨 조합 수와, 시드로 미리 생성한 192개 가상 추첨의 커버리지를 압축 후보에 포함했다.",
        "순위 5종 × 첫 범위 10종 × 후보 크기 10종 × 중간 선택 8종 × 최종 선택 20종. 시드를 바꾼 재평가는 같은 250회차를 사용했다.",""]
    for title,d in (("기준 시드 3개",search),("새 시드 3개",repeated)):
        lines.extend([title,f'원본의 회차당 5등 이상 평균 {d["rawAvg"]:.3f}게임'])
        for name,x in d["givenBaseline"].items():
            lines.append(f'{name} | {x["hitBatches"]}/750 ({100*x["hitRate"]:.2f}%) | 서로 다른 회차 {x["winningDraws"]}/250 | 5·4·3·2·1등 {x["counts"][::-1]} | 합계 {x["total"]}')
        lines.extend(map(line,sorted(d["cases"],key=score,reverse=True)[:12] if d is search else sorted(d["cases"],key=score,reverse=True)))
        lines.append("")
    lines.append("새 시드의 당첨 회차 비율 차이와 다중 비교 보정 구간")
    for x in paired:
        lines.append(f'{x["id"]:05d} | {x["baseline"]} 대비 {100*x["hitChange"]:+.3f}%p | {x["adjustedInterval"]}')
    lines.extend(["","전체 80,000개 케이스",*map(line,search["cases"])])
    (path/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    archive=json.loads((ARCHIVE/"summary.json").read_text())
    assert archive["status"]=="complete"
    assert [sha(ARCHIVE/f"search-{i}.jsonl.gz") for i in range(3)]==archive["logs"]["search"]
    assert sha(old_run/"source.zip")==json.loads((old_run/"plan.json").read_text())["sourceSha256"]
    older=prior["previous"]["previous"]["previous"]["old"]
    refs,manifest=older["old"]["old"]["old"]["prior"]["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for r in refs:
        t=r["draw"]
        r["past"]=draws[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(old_run/"source.zip") as zip_:
        for name in zip_.namelist():
            if name=="driver.cpp":
                source=zip_.read(name).decode()
                assert source.count("int main() {")==1
                (tmp/"driver_fixed40000.cpp").write_text(source.replace("int main() {","int fixed40_previous_main() {"))
            elif name.endswith((".cpp",".hpp")):
                (tmp/name).write_bytes(zip_.read(name))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as zip_:
        for file in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            zip_.write(file,file.name)
    save(out/"plan.json",dict(caseCount=80000,draws=[1001,1250],timeCutoff="T-1",
        earlyThrough=1175,searchSalt=salts,repeatSalt=fresh,raw="Case 10 unchanged for every mode",reference=baselines,
        rawInputSha256=manifest["inputSha256"],sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),
        ranking=rankings,scopes=scopes,widths=first_sizes,mid=mid,midSizes=middle_sizes,finals=end,
        primary="Equal draw weight for three seeds' indicator of at least one grade 1–5 in the final ten.",
        secondary="Prize counts by rank, total winning games, at least one of three seeds on a unique draw.",
        shortlist="Six early leaders, six full historical leaders, top early candidate for each of five method groups, largest minimum per-seed hit count.",
        uncertainty="Same historical outcomes, 30000 paired draws with multiplicity adjustment for the two fixed references."))
    with ProcessPoolExecutor(max_workers=3) as workers:
        logs=[x.result() for x in [workers.submit(run_seed,i,binary,out,refs,None) for i in range(3)]]
        search,_,_=summary(logs,None)
        for name,old in (("3441번","10번+3441번"),("1329번","10번+1329번")):
            assert search["givenBaseline"][name]["counts"]==archive["search"]["controls"][old]["final"]
        assert search["rawCounts"]==archive["search"]["raw10"]["grades"]
        picks,why=freeze(search)
        save(out/"finalists.json",dict(ids=picks,reasons=why,searchLogHashes=[sha(p) for p in logs]))
        freeze_sha=sha(out/"finalists.json")
        print(f"80,000개 전체 채점 완료. 후보 {len(picks)}개를 고정해 새 시드로 비교합니다.",flush=True)
        repeat_logs=[x.result() for x in [workers.submit(run_seed,i,binary,out,refs,[n-1 for n in picks]) for i in range(3)]]
    assert freeze_sha==sha(out/"finalists.json")
    repeated,ref,hits=summary(repeat_logs,[i-1 for i in picks])
    paired=compare(repeated,ref,hits)
    report(out,search,repeated,paired)
    sort=sorted(search["cases"],key=score,reverse=True)
    save(out/"summary.json",dict(status="complete",caseCount=len(cases),searchBatches=750*len(cases),
        repeatBatches=750*len(picks),auditedCases=len(cases),finalistsSha256=freeze_sha,
        sourceSha256=sha(out/"source.zip"),logs=dict(search=[sha(p) for p in logs],repeat=[sha(p) for p in repeat_logs]),
        search=dict(rawAvg=search["rawAvg"],rawCounts=search["rawCounts"],baseline=search["givenBaseline"],
            unique=search["unique"],leaders=sort[:20], highestTotal=max(sort,key=lambda x:x["total"]),
            betterThanBoth=sum(x["hitBatches"]>max(search["givenBaseline"][k]["hitBatches"] for k in baselines[:2]) for x in sort)),
        repeat=repeated,paired=paired))


if __name__=="__main__":
    output=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    output.mkdir()
    print(output,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-hit-rounds-80000-") as tmp:
        try:
            run(output,Path(tmp))
        except BaseException:
            save(output/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
