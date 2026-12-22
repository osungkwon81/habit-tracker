"""Compare 100 raw settings and 800 compression settings against 10+3441 and 18401."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import gzip
import hashlib
import json
from math import comb
import runpy
import subprocess
import tempfile
import traceback
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / "1001-1250-varied-raw-compression-40000-20261206"
REF = PARENT / "run-20261206T124632Z-9c6dc8de"
previous = runpy.run_path(str(PARENT / "replay.py"))
base, engine, salts, sha, save, start, send, mask, grade_final, decode = (
    previous[k] for k in ("base", "engine", "salts", "sha", "save", "start", "send", "mask", "grade_final", "decode"))
fresh = tuple(int.from_bytes(hashlib.sha256(f"lotto-80000-3441-joint-20261206-{i}".encode()).digest()[:8], "big") for i in range(3))
assert len(set((*salts,*fresh,*previous["fresh"],*previous["previous"]["fresh"])))==12
families=("최근 52회 핵심 19개 강화","오래된 이력 핵심 24개 혼합","최근·중기 핵심 번호 교차",
          "잦은 번호쌍과 드문 번호쌍 혼합","세 기간 당첨 조합 변형","기존 원본에서 세 기간 적중 강하게 가중",
          "과거 번호합·홀짝 분포에 가까운 무작위","서로 다른 기간의 번호 조각 혼합",
          "18401계열과 여러 기존 원본의 공통 후보","기간별 적중 격차를 줄이는 기존 원본 혼합")
keeps=(0,1200,2400,3600,4800,6000,7200,8400,9600,10800)
scopes=("1329번 주변 순위 76개","점수 상위 88개","핵심 수·합계 구간 112개","상위 3400의 구간 표본",
        "상위 순위와 원본 중간 구간","세 번호대별 순환","전체 점수 순위 구간",
        "1329 주변과 먼 무작위 구간","홀수 개수와 번호 합계 구간","원본 무작위 구간")
first_sizes=(76,88,112,128,144,160,192,224,256,384)
modes=("순위 앞 16개","자주 쓰인 번호로 20개","자주 쓰인 번호로 24개","드문 번호 우선",
       "순위 구간 추출","기간별 적중 점수","번호 합계 구간 순환","앞뒤 쪽 교차","잦은 번호와 드문 번호 혼합","중간 압축 생략")
mid_sizes=(16,20,24,28,36,48,56,64,96,384)
finals=("처음 10게임","무작위 10게임","번호쌍 중심 분산","회차별 이동 후 등간격","반복 번호쌍 억제",
        "최대 겹침 억제와 번호 커버리지","번호쌍 억제와 커버리지 교차","앞 4개와 구간별 6개")
cases=[(f,k,a,b,c) for f in range(10) for k in range(10) for a in range(10) for b in range(10) for c in range(8)]
assert len(set(cases))==80000
expected_per_pool=12000*sum(comb(6,k)*comb(39,6-k) for k in range(3,7))/comb(45,6)


def one(rep, binary, out, refs, ids):
    search = ids is None
    count = len(cases) if search else len(ids)
    actual_ids = list(range(len(cases))) if search else ids
    selected = set(actual_ids)
    audits = set()
    result_path = out / f'{"search" if search else "repeat"}-{rep}.jsonl.gz'
    with ExitStack() as stack:
        proc = start(stack, [binary])
        if search:
            archive = stack.enter_context(gzip.open(REF / f"search-{rep}.jsonl.gz", "rt"))
        else:
            archive = [None] * len(refs)
        result = stack.enter_context(gzip.open(result_path, "xt", compresslevel=2))
        send(proc, "0\n" if search else " ".join(map(str, (count, *ids))) + "\n")
        for ref, old in zip(refs, archive, strict=True):
            t = ref["draw"]
            seed = (0x541936faa08b + t * 1000003) ^ (salts if search else fresh)[rep]
            send(proc, " ".join(map(str, (t, rep, seed, *ref["panels"], *ref["past"]))) + "\n")
            ready = proc.stdout.readline().split()
            assert ready == ["READY", str(t), str(rep)], (t, rep, ready)
            base_hash, commit, unique = proc.stdout.readline().split()
            raw_hashes = proc.stdout.readline().split()
            assert 0 < int(unique) <= count and len(raw_hashes) == 102 and all(len(h) == 64 for h in [base_hash, commit, *raw_hashes])
            winning = ref["winning"]
            send(proc, f"{t} {mask(winning[:6])} {mask(winning[6:])}\n")
            bench = base["line"](proc, 40)
            if old:
                old = json.loads(old)
                assert old["draw"] == t and old["seed"] == rep
                assert old["rawHashes"][0] == raw_hashes[0] and old["bench"] == bench[:34], (t, rep)
            raw = base["line"](proc, 500)
            if old:
                assert old["rawHashes"][24]==raw_hashes[1]
                assert old["raw"][115:120]==bench[34:39]
                assert old["packed"][3*(18401-1)+2]==bench[39]
            first = list(map(int, proc.stdout.readline().split()))
            mids = list(map(int, proc.stdout.readline().split()))
            packed = base["line"](proc, count*3)
            events = {}
            observed = set()
            witnesses = base["line"](proc, 1)[0]
            lookup = {i: j for j,i in enumerate(actual_ids)} if not search else None
            for _ in range(witnesses):
                i, *games = base["line"](proc, 11)
                assert i not in observed and i in selected
                observed.add(i)
                assert len(set(games)) == 10 and all(0 < m < (1<<45) and m.bit_count() == 6 for m in games)
                official = grade_final(games, winning)[1:]
                score = packed[3*(i if search else lookup[i])+2]
                assert official == decode(np.array(score)).tolist()
                if not search or (i % 3 == rep and (i*37+11+rep*23)%250 == t-1001):
                    audits.add(i)
                if sum(official[:3]):
                    events[i+1] = official[:3]
            if not search:
                assert observed == selected
            result.write(json.dumps(dict(draw=t,seed=rep,commit=commit,unique=int(unique),rawHashes=raw_hashes,
                bench=bench,raw=raw,first=first,mid=mids,packed=packed,top=events),separators=(",",":"))+"\n")
            if rep == 0 and t % 25 == 0:
                result.flush()
                label = "80,000개 전체" if search else "고정 후보 새 시드"
                print(f"{label} {t}회차까지 완료", flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(audits) == (sum(i % 3 == rep for i in actual_ids) if search else count)
    return result_path


def raw_summary(raw):
    counts=raw.sum(axis=2)
    return dict(grades=raw.sum(axis=(0,1)).tolist(), avg=float(counts.mean()), median=float(np.median(counts)),
        bySeed=counts.mean(axis=0).tolist(), rated400=int((raw[:,:,4]>=400).sum()),
        atLeast400=int((counts>=400).sum()), within400To500=int(((counts>=400)&(counts<=500)).sum()),
        below200=int((counts<200).sum()), maximum=int(counts.max()), earlyAvg=float(counts[:175].mean()), distinctFirst=int((raw[:,:,0]>0).any(axis=1).sum()))


def summarize(logs, ids):
    full=ids is None
    ids=list(range(len(cases))) if full else ids
    n=len(ids)
    base_raw=np.zeros((250,3,5),dtype=np.int32)
    new_raw=np.zeros((250,3,5),dtype=np.int32)
    controls=np.zeros((250,3,5,5),dtype=np.int32)
    old18401=np.zeros((250,3,5),dtype=np.int32)
    tested_raw=np.zeros((250,3,100,5),dtype=np.int32)
    raw_by_case=np.array(ids)//800
    control_stages=np.zeros((2,2,5),dtype=np.int32)
    final_by_seed=np.zeros((n,3,5),dtype=np.int32)
    stage_totals=np.zeros((n,2,5),dtype=np.int32)
    by_period=np.zeros((n,2,5),dtype=np.int32)
    first_draws=np.zeros((n,2),dtype=np.int32)
    winning_draws=np.zeros(n,dtype=np.int32)
    winning_batches=np.zeros((n,2,3),dtype=np.int32)
    repeat=None if full else np.zeros((250,3,n,5),dtype=np.int32)
    uniques=[]
    commits=set()
    witnesses={}
    with ExitStack() as stack:
        text=[stack.enter_context(gzip.open(p,"rt")) for p in logs]
        for t,lines in enumerate(zip(*text,strict=True)):
            draw=t+1001
            rows=[json.loads(line) for line in lines]
            assert [(row["draw"],row["seed"]) for row in rows]==[(draw,r) for r in range(3)]
            raw=np.array([x["raw"] for x in rows],dtype=np.int32).reshape(3,100,5)
            tested_raw[t]=raw
            for rep,row in enumerate(rows):
                commits.add(row["commit"]); uniques.append(row["unique"])
                bench=np.array(row["bench"],dtype=np.int32)
                base_raw[t,rep]=bench[:5]
                controls[t,rep,:3]=decode(bench[15:18])
                controls[t,rep,3:]=decode(bench[[33,39]])
                old18401[t,rep]=bench[34:39]
                new_raw[t,rep]=bench[28:33]
                control_stages[0]+=bench[5:15].reshape(2,5)
                control_stages[1]+=bench[18:28].reshape(2,5)
                assert (controls[t,rep,0]<=bench[10:15]).all() and (bench[10:15]<=bench[5:10]).all()
                assert (controls[t,rep,2]<=bench[23:28]).all() and (bench[23:28]<=bench[18:23]).all()
                for id_,gr in row["top"].items(): witnesses.setdefault(int(id_),[]).append(dict(draw=draw,seed=rep,grades=gr))
            encoded=np.array([r["packed"] for r in rows],dtype=np.int32).reshape(3,n,3)
            first=np.stack([np.array(row["first"],dtype=np.int32).reshape(-1,5)[codes[:,0]]
                             for row,codes in zip(rows,encoded,strict=True)])
            mid=np.stack([np.array(row["mid"],dtype=np.int32).reshape(-1,5)[codes[:,1]]
                           for row,codes in zip(rows,encoded,strict=True)])
            grades=decode(encoded[:,:,2])
            assert (grades.sum(axis=2)<=10).all()
            assert (grades<=mid).all() and (mid<=first).all() and (first<=raw[:,raw_by_case,:]).all()
            final_by_seed+=grades.transpose(1,0,2)
            stage_totals[:,0]+=first.sum(axis=0)
            stage_totals[:,1]+=mid.sum(axis=0)
            period=int(draw>1175)
            by_period[:,period]+=grades.sum(axis=0)
            first_draws[:,period]+=(grades[:,:,0]>0).any(axis=0)
            winning_draws+=(grades>0).any(axis=(0,2))
            for k,pool in enumerate((first,mid,grades)):
                winning_batches[:,period,k]+=(pool>0).any(axis=2).sum(axis=0)
            if repeat is not None: repeat[t]=grades
    assert len(uniques)==len(commits)==750
    base=raw_summary(base_raw); raw=raw_summary(new_raw)
    raw_profiles=[dict(rawId=i+1, family=families[i//10], retained=keeps[i%10], **raw_summary(tested_raw[:,:,i]))
                  for i in range(100)]
    result=[]
    for i,idx in enumerate(ids):
        family,keep,fst,mid,ff=cases[idx]
        own_raw=raw_profiles[idx//800]
        final=final_by_seed[i].sum(axis=0).tolist()
        found=witnesses.get(idx+1,[])
        assert [sum(w["grades"][j] for w in found) for j in range(3)]==final[:3]
        result.append(dict(id=idx+1,rawId=idx//800+1,family=families[family],retained=keeps[keep],
            rawAvg=own_raw["avg"],rawEarlyAvg=own_raw["earlyAvg"],rawFirst=own_raw["grades"][0],
            scope=scopes[fst],firstSize=first_sizes[fst],midPolicy=modes[mid],
            midSize=min(first_sizes[fst],mid_sizes[mid]),finalPolicy=finals[ff],
            first=stage_totals[i,0].tolist(),mid=stage_totals[i,1].tolist(),final=final,finalTotal=sum(final),
            finalBySeed=final_by_seed[i].tolist(),finalByPeriod=by_period[i].tolist(),finalFirstDraws=first_draws[i].tolist(),
            winningDraws=int(winning_draws[i]), winningBatchesByPeriod=winning_batches[i].tolist(), top=found))
    refs={}
    for c,label in enumerate(("759번+1329번","균등 무작위","10번+1329번","10번+3441번","이전 18401번")):
        data=controls[:,:,c]
        totals=data.sum(axis=(0,1)).tolist()
        refs[label]=dict(final=totals,finalTotal=sum(totals),earlyTotal=int(data[:175].sum()),bySeed=data.sum(axis=0).tolist(),
            firstEvents=[[int(t+1001),int(r)] for t,r in np.argwhere(data[:,:,0]>0)],
            first=control_stages[0 if c==0 else 1,0].tolist() if c in (0,2) else None,
            mid=control_stages[0 if c==0 else 1,1].tolist() if c in (0,2) else None,
            winningDraws=int((data>0).any(axis=(1,2)).sum()), winningBatches=int((data>0).any(axis=2).sum()))
    return dict(raw759=base,raw10=raw,raw18401=raw_summary(old18401),rawProfiles=raw_profiles,controls=refs,cases=result,
        uniqueFinals=dict(min=min(uniques),avg=float(np.mean(uniques)),max=max(uniques))),controls,repeat,tested_raw,new_raw


def rank(x):
    return sum(x["finalFirstDraws"]), x["final"][0], x["finalTotal"], x["rawAvg"], -x["id"]


def early_rank(x):
    row=x["finalByPeriod"][0]
    return x["finalFirstDraws"][0], row[0], sum(row), x["rawEarlyAvg"], -x["id"]


def shortlist(data):
    rows=data["cases"]
    choices={}
    raw_top=max(data["rawProfiles"],key=lambda x:x["earlyAvg"])["rawId"]
    raw_top_full=max(data["rawProfiles"],key=lambda x:x["avg"])["rawId"]
    target=data["controls"]["10번+3441번"]
    early_joint=[x for x in rows if x["rawEarlyAvg"]>=data["raw10"]["earlyAvg"] and sum(x["finalByPeriod"][0])>=target["earlyTotal"]]
    full_joint=[x for x in rows if x["rawAvg"]>=data["raw10"]["avg"] and x["finalTotal"]>=target["finalTotal"]]
    for kind,selected in (
        ("전반 순위 상위",sorted(rows,key=early_rank,reverse=True)[:5]),
        ("전체 탐색 순위 상위",sorted(rows,key=rank,reverse=True)[:5]),
        ("전반 최종 당첨 최대",[max(rows,key=lambda x:(sum(x["finalByPeriod"][0]),x["winningBatchesByPeriod"][0][2],-x["id"]))]),
        ("전체 최종 당첨 최대",[max(rows,key=lambda x:(x["finalTotal"],-x["id"]))]),
        ("원본 계열별 전반 1위",[max((x for x in rows if x["family"]==k),key=early_rank) for k in families]),
        ("전반 원본 평균 1위",[max((x for x in rows if x["rawId"]==raw_top),key=early_rank)]),
        ("전체 원본 평균 1위",[max((x for x in rows if x["rawId"]==raw_top_full),key=rank)]),
        ("전반 원본·최종 동시 개선",sorted(early_joint,key=early_rank,reverse=True)[:4]),
        ("전체 원본·최종 동시 개선",sorted(full_joint,key=lambda x:(x["finalTotal"],x["rawAvg"]),reverse=True)[:4]),
    ):
        for row in selected:
            choices.setdefault(row["id"],[]).append(kind)
    return sorted(choices),choices


def paired(repeated, controls, outcomes, raw_by_profile, old_raw):
    total=outcomes.sum(axis=3)
    rng=np.random.default_rng(0x80000db17)
    weights=rng.multinomial(250,np.full(250,1/250),size=30000)
    ref=controls[:,:,3].sum(axis=2)
    ref_raw=old_raw.sum(axis=2)
    scenarios=[]
    for i,row in enumerate(repeated["cases"]):
        delta=total[:,:,i]-ref
        raw_delta=raw_by_profile[:,:,row["rawId"]-1].sum(axis=2)-ref_raw
        scenarios.append((row["id"],delta.sum(axis=0),delta.mean(axis=1),raw_delta.mean(axis=1)))
    final_values=np.column_stack([r[2] for r in scenarios])
    raw_values=np.column_stack([r[3] for r in scenarios])
    sampled=weights@np.hstack((final_values,raw_values))/250
    alpha=.05/(4*len(scenarios))
    limits=np.quantile(sampled,[alpha,1-alpha],axis=0).T
    n=len(scenarios)
    return [dict(id=id_,baseline=3,finalDeltaBySeed=byseed.tolist(),delta=float(delta.mean()),
                 rawDelta=float(raw_delta.mean()),adjustedInterval=limits[i].tolist(),rawAdjustedInterval=limits[i+n].tolist())
        for i,(id_,byseed,delta,raw_delta) in enumerate(scenarios)]


def row(x):
    return (f'{x["id"]:05d} | 원본 {x["rawId"]:02d}, {x["family"]}, {x["retained"]}개 유지 | '
            f'{x["scope"]} | 12,000→{x["firstSize"]}→{x["midSize"]}→10 | 원본 5등 이상 평균 {x["rawAvg"]:.2f} | '
            f'{x["midPolicy"]} / {x["finalPolicy"]} | 압축 5등 이상 합 {sum(x["first"])}→{sum(x["mid"])}→{x["finalTotal"]} | '
            f'최종 5·4·3·2·1등 {x["final"][::-1]} | 10게임당 {x["finalTotal"]/750:.4f}')


def report(out, search, repeated, pairs):
    lines=["10번+3441번 기준 원본·압축 80,000개 비교","",
        "1001~1250회, 각 회차 직전까지만 입력. 100개 원본 각각에 압축 800개를 적용했다.",
        "원본 10계열 × 기존 후보 유지율 10개 × 첫 압축 10종 × 중간 압축 10종 × 최종 선택 8종.",
        "10번+3441번과 기존 18401번을 비교 기준으로 재현했다. 759번+1329번, 10번+1329번 및 균등 무작위도 포함했다.",
        "기준 시드 3개로 전체를 채점하고 고정 후보만 다른 시드 3개로 검증했다. 평가 회차는 동일하다.",""]
    for title,data in (("기준 시드",search),("새 시드",repeated)):
        lines.append(title)
        for x in sorted(data["rawProfiles"],key=lambda x:x["avg"],reverse=True)[:10]:
            lines.append(f'원본 {x["rawId"]:02d} | {x["family"]} | 5등 이상 평균 {x["avg"]:.3f} | '
                         f'400~500개인 재생 {x["within400To500"]}/750 | 중앙값 {x["median"]:.1f}')
        for key in ("raw759","raw10","raw18401"):
            v=data[key]
            lines.append(f'{key} | 회차당 5등 이상 평균 {v["avg"]:.3f} | 5·4·3·2·1등 {v["grades"][::-1]}')
        for name,v in data["controls"].items():
            lines.append(f'{name} | 최종 5·4·3·2·1등 {v["final"][::-1]} | 합 {v["finalTotal"]}')
        sorted_cases=sorted(data["cases"],key=rank,reverse=True)
        lines.extend(map(row,sorted_cases[:12] if data is search else sorted_cases))
        lines.append("")
    lines.append("새 시드 회차당 최종 당첨 차이의 다중 비교 보정 구간")
    for x in pairs:
        name={0:"759번+1329번",2:"10번+1329번",3:"10번+3441번"}[x["baseline"]]
        lines.append(f'{x["id"]:05d} | {name} 대비 최종 {x["delta"]:+.4f} {x["adjustedInterval"]} | 원본 {x["rawDelta"]:+.3f} {x["rawAdjustedInterval"]}')
    lines.extend(["","전체 80,000개 케이스",*map(row,search["cases"])])
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    ref=json.loads((REF/"summary.json").read_text())
    assert ref["status"]=="complete"
    assert [sha(REF/f"search-{i}.jsonl.gz") for i in range(3)]==ref["logs"]["search"]
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    ancestor=previous["previous"]["previous"]["previous"]["previous"]["old"]
    refs,manifest=ancestor["old"]["old"]["old"]["prior"]["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for r in refs:
        t=r["draw"]
        r["past"]=draws[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(REF/"source.zip") as archive:
        for name in archive.namelist():
            if name=="driver.cpp":
                source=archive.read(name).decode()
                assert source.count("int main() {")==1
                (tmp/"driver_varied40000.cpp").write_text(source.replace("int main() {","int review_varied_40000_main() {"))
            elif name.endswith((".cpp",".hpp")):
                (tmp/name).write_bytes(archive.read(name))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as archive:
        for file in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            archive.write(file,file.name)
    save(out/"plan.json",dict(draws=[1001,1250],inputCutoff="T-1",earlyThrough=1175,caseCount=len(cases),
        inputSha256=manifest["inputSha256"],sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),
        searchSalts=salts, repeatSalts=fresh, targetRawMean=[400,500],
        expectedRawForFairDraw=expected_per_pool,
        controls=["759번+1329번","10번+1329번","10번+3441번","이전 18401번","균등 무작위"],
        primary="Same original T-1 and seeds. Evaluate both proximity to 400–500 raw mean and final prize counts; preserve final rank counts.",
        dimensions=dict(rawFamilies=families,kept=keeps,scopes=scopes,firstSizes=first_sizes,middleTrims=mid_sizes,middle=modes,final=finals),
        shortlist="Early top five, all-round top five, high all-prize totals early and full, early top per raw family, best compression on top-average raw pools.",
        ordering=["final first distinct draws","final first count","total final prizes","raw mean","case id"],
        uncertainty="Repeated historical outcomes. 30000 paired bootstrap draws with family-wise correction for all frozen comparisons."))
    with ProcessPoolExecutor(max_workers=3) as pool:
        search_logs=[f.result() for f in [pool.submit(one,i,binary,out,refs,None) for i in range(3)]]
        searched,_,_,_,_=summarize(search_logs,None)
        assert searched["raw10"]["grades"]==ref["search"]["raw10"]["grades"]
        assert searched["controls"]["10번+1329번"]["final"]==ref["search"]["controls"]["10번+1329번"]["final"]
        assert searched["controls"]["759번+1329번"]["final"]==ref["search"]["controls"]["759번+1329번"]["final"]
        frozen,reasons=shortlist(searched)
        save(out/"finalists.json",dict(ids=frozen,reasons=reasons,searchLogs=[sha(p) for p in search_logs]))
        freeze_hash=sha(out/"finalists.json")
        print(f"80,000개 전체 채점 완료. 후보 {len(frozen)}개를 고정해 새 시드로 확인합니다.",flush=True)
        repeat_logs=[f.result() for f in [pool.submit(one,i,binary,out,refs,[x-1 for x in frozen]) for i in range(3)]]
    assert sha(out/"finalists.json")==freeze_hash
    repeated,controls,outcomes,tested_raw,old_raw=summarize(repeat_logs,[x-1 for x in frozen])
    confidence=paired(repeated,controls,outcomes,tested_raw,old_raw)
    report(out,searched,repeated,confidence)
    order=sorted(searched["cases"],key=rank,reverse=True)
    first_counts=[x["final"][0] for x in searched["cases"]]
    save(out/"summary.json",dict(status="complete",caseCount=len(cases),searchBatches=750*len(cases),
        repeatBatches=750*len(frozen),independentlyAuditedSearchCases=len(cases),frozenHash=freeze_hash,
        sourceSha256=sha(out/"source.zip"),logs=dict(search=[sha(p) for p in search_logs],repeat=[sha(p) for p in repeat_logs]),
        searchTop=order[:20],searchHighestTotal=max(order,key=lambda x:x["finalTotal"]),
        searchJointBetter=sum(x["rawAvg"]>searched["raw10"]["avg"] and x["finalTotal"]>searched["controls"]["10번+3441번"]["finalTotal"] for x in order),
        expectedRawForFairDraw=expected_per_pool,
        searchFirstDistribution={str(k):first_counts.count(k) for k in sorted(set(first_counts))},
        search={k:v for k,v in searched.items() if k!="cases"},repeat=repeated,paired=confidence))


if __name__=="__main__":
    output=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    output.mkdir()
    print(output,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-joint-80000-") as tmp:
        try:
            run(output,Path(tmp))
        except BaseException:
            save(output/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
