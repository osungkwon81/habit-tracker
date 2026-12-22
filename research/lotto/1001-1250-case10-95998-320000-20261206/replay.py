"""Test 320,000 variations of the 95998 final-ten compression of raw case 10."""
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
OLDER=ROOT.parent/"1001-1250-case10-12155-160000-20261206"
ARCHIVE=OLDER/"run-20261206T131427Z-06db16a4"
prior=runpy.run_path(str(OLDER/"replay.py"))
base,engine,sha,save,start,send,mask,grade_final,decode=(
    prior[k] for k in ("base","engine","sha","save","start","send","mask","grade_final","decode"))
salts=prior["fresh"]
fresh=tuple(int.from_bytes(hashlib.sha256(f"lotto-95998-320000-20261206-{i}".encode()).digest()[:8],"big") for i in range(3))
assert len(set((*salts,*fresh,*prior["salts"],*prior["prior"]["fresh"],*prior["prior"]["prior"]["fresh"])))==15
rank_weights=((.43,-.18,.12,0),(.25,-.10,.08,0),(.67,-.22,.10,0),(.43,0,.12,0),(.43,-.30,.28,0),
              (.32,.24,.20,0),(.27,.10,.41,0),(.43,-.18,.12,.10),(.31,.05,.20,-.09),(.24,.15,.33,.12))
rankings=("95998 기준 순위","최근과 중기 약화","최근 강화","중기 감점 제거","중기 감점·장기 강화",
          "최근·중기·장기 혼합","장기 중심","95998 순위에 원본 공통 가점","원본 공통 감점","긴 기간·원본 공통 가점")
scopes=(*(f"상위 {n}개 구간별 표본" for n in (1800,2400,3000,3600,4800,7200)),
        "상위 3600의 최근 순위와 기간별 적중 순위 2대1",
        "최근 중상위 구간과 드문 번호 세 개 순위 교차")
first_sizes=(72,96,112,128,144,160,176,192,208,224)
middle_sizes=(20,24,28,32,40,48,56,64,72,84)
mid=("앞부분 유지","순위 구간별 무작위","95998과 같은 번호 합계 구간","중앙을 좁힌 번호 합계 구간",
     "중앙을 더 좁힌 번호 합계 구간","합계와 번호 범위로 배분","세 번호대 구성별 배분","홀수 개수별 배분",
     "드문 번호 우선","자주 고른 번호 우선")
light=("중간 후보 균등 추출","중간 후보 열 구간 추출","고정 간격","앞뒤 교차","홀수 순위 일부와 구간별 표본")
objectives=("동시 당첨 위험 합과 새 번호","최대 동시 당첨 우선 억제","동시 당첨 위험 합과 최대 교차",
            "번호 사용 횟수 평탄화","가상 추첨 커버리지","95998처럼 위험 합을 줄이는 한 번의 교체",
            "최대 동시 당첨과 전체 합을 함께 줄이는 교체")
anchors=("앞 후보로 시작","가운데 후보로 시작","마지막 후보로 시작","난수 위치로 시작","평가 규칙으로 시작")
end=(*light,*(f"{objective} / {anchor}" for objective in objectives for anchor in anchors))
cases=[(r,s,w,m,f) for r in range(10) for s in range(8) for w in range(10) for m in range(10) for f in range(40)]
assert len(set(cases))==320000
baselines=("95998번","12155번","동일 원본 균등 무작위")


def run_seed(rep,binary,out,refs,ids,archived_index):
    search=ids is None
    expected=list(range(len(cases))) if search else ids
    audited=set()
    path=out/f'{"search" if search else "repeat"}-{rep}.jsonl.gz'
    with ExitStack() as stack:
        proc=start(stack,[binary])
        send(proc,"0\n" if search else " ".join(map(str,(len(ids),*ids)))+"\n")
        archived=stack.enter_context(gzip.open(ARCHIVE/f"repeat-{rep}.jsonl.gz","rt")) if search else [None]*len(refs)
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
                assert (old["draw"],old["rep"])==(draw,rep)
                assert old["rawHash"]==raw_hash and old["raw"]==values[:5]
                assert [old["scores"][archived_index],*old["controls"][:2]]==values[5:], (draw,rep)
            for j in range(len(baselines)):
                games=base["line"](proc,10)
                assert len(set(games))==10 and all(0<m<1<<45 and m.bit_count()==6 for m in games)
                assert grade_final(games,answer)[1:]==decode(np.array(values[5+j])).tolist()
            scores=proc.stdout.readline().strip()
            assert scores.count(" ")+1==len(expected)
            checked=set()
            witnesses=[]
            witness_count=base["line"](proc,1)[0]
            graded=None if not witness_count else np.fromstring(scores,sep=" ",dtype=np.int32)
            for _ in range(witness_count):
                i,*games=base["line"](proc,11)
                assert i not in checked and len(set(games))==10 and all(0<m<1<<45 and m.bit_count()==6 for m in games)
                checked.add(i)
                index=i if search else locations[i]
                count=grade_final(games,answer)[1:]
                assert count==decode(np.array(graded[index])).tolist()
                if not search or (i%3==rep and (i*37+11+rep*23)%250==draw-1001): audited.add(i)
                if sum(count[:3]): witnesses.append([i+1,*count[:3]])
            if not search: assert checked==set(expected)
            log.write(json.dumps(dict(draw=draw,rep=rep,rawHash=raw_hash,commit=commit,unique=int(unique),
                raw=values[:5],controls=values[5:],witnesses=witnesses),separators=(",",":"))[:-1]+
                ',"scores":['+scores.replace(" ",",")+"]}\n")
            if rep==0 and draw%25==0:
                log.flush()
                print(f'{"320,000개 전체" if search else "새 시드 고정 후보"} {draw}회차까지 완료',flush=True)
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
    references=np.zeros((250,3,len(baselines),5),dtype=np.int32)
    repeat=None if full else np.zeros((250,3,n),dtype=bool)
    commitments=set()
    witnesses={}
    by_top_rank=[{} for _ in range(3)]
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
                    for rank, number in enumerate((a,b,c)):
                        if number:
                            row=by_top_rank[rank]
                            row[(draw,rep)]=row.get((draw,rep),0)+number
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
            midPolicy=mid[m],midSize=middle_sizes[w],finalPolicy=end[f],
            finalPolicyId=f, counts=final, total=sum(final),hitBatches=hit_count,hitRate=hit_count/750,
            hitsBySeed=hit_counts[i].tolist(),hitsByPeriod=hits_period[i].tolist(),winningDraws=int(distinct[i]),
            firstDistinctDraws=int(first_distinct[i]),top=found))
    return dict(rawAvg=float(raw.sum(axis=2).mean()), rawCounts=raw.sum(axis=(0,1)).tolist(),
        givenBaseline=methods,cases=candidates, unique=dict(min=min(unique),avg=float(np.mean(unique)),max=max(unique)),
        topEvents=[[[draw,seed,count] for (draw,seed),count in sorted(rank.items())] for rank in by_top_rank]),references,repeat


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
                                    for a,b in ((a,a+5) for a in range(0,40,5))]),
        ("기준 시드별 최저 당첨 회차 우선",[max(stock,key=lambda x:(min(x["hitsBySeed"]),x["hitBatches"],-x["id"]))]),
        ("탐색에서 1·2등이 나온 후보 중 당첨 회차 비율 상위",
         [max(group,key=score) for k in (0,1) if (group:=[row for row in stock if row["counts"][k]])]),
    ):
        for row in items: ids.setdefault(row["id"],[]).append(title)
    return sorted(ids),ids


def compare(repeated,controls,hits):
    weights=np.random.default_rng(0x4a780615).multinomial(250,np.full(250,1/250),size=30000)
    out=[]
    for c in range(len(baselines)):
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
    lines=["10번 원본과 95998번 압축 변형 320,000개 비교","","1001~1250회, 회차마다 직전 회차까지의 입력만 썼다.",
        "당첨 회차 비율은 회차마다 세 시드의 5등 이상 유무를 먼저 평균하고, 250회의 평균을 낸 값이다. 분모 750은 재생 횟수다.",
        "한 시드라도 당첨이 나온 고유 회차 수를 별도 표기한다. 이는 세 번의 생성 기회에서 본 측정치다.",
        "같은 10번 원본에서 서로 다른 게임 10개를 균등 추출해 무작위 기준으로 사용했다.",
        "공정 무작위 가정의 두 게임 동시 당첨 조합 수와, 시드로 미리 생성한 192개 가상 추첨의 커버리지를 압축 후보에 포함했다.",
        "순위 가중치 10종 × 첫 범위 8종 × 후보 크기 10종 × 중간 선택 10종 × 최종 선택 40종. 시드를 바꾼 재평가는 같은 250회차를 사용했다.",""]
    for title,d in (("이전 재평가의 시드 3개로 탐색",search),("새 시드 3개로 고정 후보 재평가",repeated)):
        lines.extend([title,f'원본의 회차당 5등 이상 평균 {d["rawAvg"]:.3f}게임'])
        for name,x in d["givenBaseline"].items():
            lines.append(f'{name} | {x["hitBatches"]}/750 ({100*x["hitRate"]:.2f}%) | 서로 다른 회차 {x["winningDraws"]}/250 | 5·4·3·2·1등 {x["counts"][::-1]} | 합계 {x["total"]}')
        lines.extend(map(line,sorted(d["cases"],key=score,reverse=True)[:12] if d is search else sorted(d["cases"],key=score,reverse=True)))
        lines.append("")
    lines.append("새 시드의 당첨 회차 비율 차이와 다중 비교 보정 구간")
    for x in paired:
        lower,upper=x["adjustedInterval"]
        lines.append(f'{x["id"]:05d} | {x["baseline"]} 대비 {100*x["hitChange"]:+.3f}%p | '
                     f'[{100*lower:+.2f}, {100*upper:+.2f}]%p')
    lines.extend(["","전체 320,000개 케이스",*map(line,search["cases"])])
    (path/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    archive=json.loads((ARCHIVE/"summary.json").read_text())
    assert archive["status"]=="complete"
    assert [sha(ARCHIVE/f"repeat-{i}.jsonl.gz") for i in range(3)]==archive["logs"]["repeat"]
    assert sha(ARCHIVE/"source.zip")==json.loads((ARCHIVE/"plan.json").read_text())["sourceSha256"]
    archived_index=json.loads((ARCHIVE/"finalists.json").read_text())["ids"].index(95998)
    confirmed=next(x for x in archive["repeat"]["cases"] if x["id"]==95998)
    remembered={k: confirmed[k] for k in ("id","rank","scope","firstSize","midPolicy","midSize","finalPolicy","finalPolicyId")}
    remembered.update(rawCase=10,sourceSha256=archive["sourceSha256"],historicalCaseIndex=[2,9,9,7,37])
    older=prior["prior"]["prior"]["previous"]["previous"]["previous"]["old"]
    refs,manifest=older["old"]["old"]["old"]["prior"]["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for r in refs:
        t=r["draw"]
        r["past"]=draws[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(ARCHIVE/"source.zip") as zip_:
        for name in zip_.namelist():
            if name=="driver.cpp":
                source=zip_.read(name).decode()
                assert source.count("int main() {")==1
                (tmp/"driver_case160000.cpp").write_text(source.replace("int main() {","int previous_case160000_main() {"))
            elif name.endswith((".cpp",".hpp")):
                (tmp/name).write_bytes(zip_.read(name))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as zip_:
        for file in (ROOT/"driver.cpp",ROOT/"raw10.hpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            zip_.write(file,file.name)
    save(out/"plan.json",dict(caseCount=320000,draws=[1001,1250],timeCutoff="T-1",
        earlyThrough=1175,searchSalt=salts,repeatSalt=fresh,raw="Case 10 unchanged for every mode",reference=baselines, remembered95998=remembered,
        rawInputSha256=manifest["inputSha256"],sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),
        ranking=rankings,weights=rank_weights,scopes=scopes,widths=first_sizes,mid=mid,midSizes=middle_sizes,finals=end,
        primary="Equal draw weight for three seeds' indicator of at least one grade 1–5 in the final ten.",
        secondary="Prize counts by rank, total winning games, at least one of three seeds on a unique draw.",
        shortlist="Six early leaders, six full historical leaders, top early candidate for each of eight method groups, largest minimum per-seed hit count, and highest hit-rate candidate of each rank 1 and 2 if present.",
        uncertainty="Same historical outcomes, 30000 paired draws with multiplicity adjustment for the three fixed references."))
    with ProcessPoolExecutor(max_workers=3) as workers:
        logs=[x.result() for x in [workers.submit(run_seed,i,binary,out,refs,None,archived_index) for i in range(3)]]
        search,_,_=summary(logs,None)
        targets=[confirmed,*(archive["repeat"]["givenBaseline"][k] for k in baselines[1:])]
        for name,previous in zip(baselines,targets,strict=True):
            for key in ("counts","hitBatches","hitsBySeed","winningDraws"):
                assert search["givenBaseline"][name][key]==previous[key], (name,key)
        assert search["rawCounts"]==archive["repeat"]["rawCounts"]
        picks,why=freeze(search)
        save(out/"finalists.json",dict(ids=picks,reasons=why,searchLogHashes=[sha(p) for p in logs]))
        freeze_sha=sha(out/"finalists.json")
        print(f"320,000개 전체 채점 완료. 후보 {len(picks)}개를 고정해 새 시드로 비교합니다.",flush=True)
        repeat_logs=[x.result() for x in [workers.submit(run_seed,i,binary,out,refs,[n-1 for n in picks],archived_index) for i in range(3)]]
    assert freeze_sha==sha(out/"finalists.json")
    repeated,ref,hits=summary(repeat_logs,[i-1 for i in picks])
    paired=compare(repeated,ref,hits)
    report(out,search,repeated,paired)
    sort=sorted(search["cases"],key=score,reverse=True)
    save(out/"summary.json",dict(status="complete",caseCount=len(cases),searchBatches=750*len(cases),
        repeatBatches=750*len(picks),auditedCases=len(cases),finalistsSha256=freeze_sha,
        sourceSha256=sha(out/"source.zip"),reportSha256=sha(out/"결과.txt"), remembered95998=remembered,logs=dict(search=[sha(p) for p in logs],repeat=[sha(p) for p in repeat_logs]),
        search=dict(rawAvg=search["rawAvg"],rawCounts=search["rawCounts"],baseline=search["givenBaseline"],
            unique=search["unique"],leaders=sort[:20], highestTotal=max(sort,key=lambda x:x["total"]),
            topEvents=search["topEvents"],
            casesWithEachRank=[sum(x["counts"][k]>0 for x in sort) for k in range(5)],
            betterThanAll=sum(x["hitBatches"]>max(search["givenBaseline"][k]["hitBatches"] for k in baselines) for x in sort)),
        repeat=repeated,paired=paired))


if __name__=="__main__":
    output=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    output.mkdir()
    print(output,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-95998-320000-") as tmp:
        try:
            run(output,Path(tmp))
        except BaseException:
            save(output/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
