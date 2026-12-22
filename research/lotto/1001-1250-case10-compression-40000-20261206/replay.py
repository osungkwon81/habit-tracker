"""Keep raw 10 fixed and compare 40,000 variations on the 1329 compression stages."""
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

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / "1001-1250-raw-compression-20000-20261206"
REF = PARENT / "run-20261206T122711Z-bcaa8ab1"
previous = runpy.run_path(str(PARENT / "replay.py"))
base, engine, salts, sha, save, start, send, mask, grade_final, decode = (
    previous[k] for k in ("base", "engine", "salts", "sha", "save", "start", "send", "mask", "grade_final", "decode"))
fresh = tuple(int.from_bytes(hashlib.sha256(f"lotto-40000-raw-10-fixed-20261206-{i}".encode()).digest()[:8], "big") for i in range(3))
assert len(set((*salts, *fresh, *previous["fresh"], *previous["previous"]["fresh"]))) == 12
rankings = ("공통 후보와 과거 적중", "세 기간 고른 적중", "최근 적중 우선", "드문 번호 세 개 우선", "균등 난수 순서")
scopes = ("기존 1329 주변 연속 순위", "1329 주변과 먼 순위 교차", "전체 구간 표본",
          "상위와 1329 주변 혼합", "핵심 번호 개수·합계 구간", "원본 간 공통 출현별 순환",
          "세 번호대 구성별 순환", "중간과 후반 순위 혼합", "전체 순위 일정 간격으로 순환", "상위 3000에서 구간 추출")
sizes = (40,52,64,76,88,104,128,160,208,272)
ordinary_mid = (14,16,18,20,24,28,36,44,54,62)
offsets = (760,880,960,1016,1040,1072,1136,1240,1440,1720)
modes = ("자주 쓰인 번호와 시드", "드문 번호 우선", "앞뒤 양끝 교차", "순위별 구간 추출",
         "세 기간 적중", "첫 후보에 가까운 쪽과 끝 후보에 먼 쪽", "중간 압축 생략", "앞쪽 절반과 뒤쪽 무작위")
finals = ("중간 후보 앞 10개", "전체에서 무작위", "열 구간별 한 게임", "시드 이동 후 등간격",
          "최대 번호 겹침 억제", "번호쌍·세 번호 반복 억제", "한두 번호 공유 및 과도한 겹침 억제",
          "앞 4개 고정 후 번호 커버리지", "최대 겹침·번호 커버리지 교차", "앞쪽·뒤쪽 구간 번갈아 한 게임")
cases = [(r,s,w,m,f) for r in range(5) for s in range(10) for w in range(10) for m in range(8) for f in range(10)]
assert len(set(cases)) == 40000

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
            assert 0 < int(unique) <= count and len(raw_hashes) == 1 and all(len(h) == 64 for h in [base_hash, commit, *raw_hashes])
            winning = ref["winning"]
            send(proc, f"{t} {mask(winning[:6])} {mask(winning[6:])}\n")
            bench = base["line"](proc, 28)
            if old:
                old = json.loads(old)
                assert old["draw"] == t and old["seed"] == rep
                assert old["rawHashes"][9] == raw_hashes[0] and old["bench"] == bench[:18], (t, rep)
            raw = base["line"](proc, 5)
            if old:
                assert old["raw"][45:50] == raw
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
                label = "40,000개 전체" if search else "고정 후보 새 시드"
                print(f"{label} {t}회차까지 완료", flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(audits) == (sum(i % 3 == rep for i in actual_ids) if search else count)
    return result_path


def raw_summary(raw):
    counts=raw.sum(axis=2)
    return dict(grades=raw.sum(axis=(0,1)).tolist(), avg=float(counts.mean()), median=float(np.median(counts)),
        bySeed=counts.mean(axis=0).tolist(), rated400=int((raw[:,:,4]>=400).sum()),
        atLeast400=int((counts>=400).sum()), distinctFirst=int((raw[:,:,0]>0).any(axis=1).sum()))


def summarize(logs, ids):
    full=ids is None
    ids=list(range(len(cases))) if full else ids
    n=len(ids)
    base_raw=np.zeros((250,3,5),dtype=np.int32)
    new_raw=np.zeros((250,3,5),dtype=np.int32)
    controls=np.zeros((250,3,3,5),dtype=np.int32)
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
            raw=np.array([x["raw"] for x in rows],dtype=np.int32)
            new_raw[t]=raw
            for rep,row in enumerate(rows):
                commits.add(row["commit"]); uniques.append(row["unique"])
                bench=np.array(row["bench"],dtype=np.int32)
                base_raw[t,rep]=bench[:5]
                controls[t,rep]=decode(bench[15:18])
                control_stages[0]+=bench[5:15].reshape(2,5)
                control_stages[1]+=bench[18:].reshape(2,5)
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
            assert (grades<=mid).all() and (mid<=first).all() and (first<=raw[:,None,:]).all()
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
    result=[]
    for i,idx in enumerate(ids):
        r,s,w,m,f=cases[idx]
        final=final_by_seed[i].sum(axis=0).tolist()
        found=witnesses.get(idx+1,[])
        assert [sum(w["grades"][j] for w in found) for j in range(3)]==final[:3]
        result.append(dict(id=idx+1,ranking=rankings[r],scope=scopes[s],start=offsets[w]+1 if s==0 else None,
            firstSize=sizes[w],midPolicy=modes[m],midSize=sizes[w] if m==6 else ordinary_mid[w],finalPolicy=finals[f],
            first=stage_totals[i,0].tolist(),mid=stage_totals[i,1].tolist(),final=final,finalTotal=sum(final),
            finalBySeed=final_by_seed[i].tolist(),finalByPeriod=by_period[i].tolist(),finalFirstDraws=first_draws[i].tolist(),
            winningDraws=int(winning_draws[i]), winningBatchesByPeriod=winning_batches[i].tolist(), top=found))
    refs={}
    for c,label in enumerate(("759번+1329번","균등 무작위","10번+1329번")):
        data=controls[:,:,c]
        totals=data.sum(axis=(0,1)).tolist()
        refs[label]=dict(final=totals,finalTotal=sum(totals),bySeed=data.sum(axis=0).tolist(),
            firstEvents=[[int(t+1001),int(r)] for t,r in np.argwhere(data[:,:,0]>0)],
            first=control_stages[0 if c==0 else 1,0].tolist() if c!=1 else None,
            mid=control_stages[0 if c==0 else 1,1].tolist() if c!=1 else None,
            winningDraws=int((data>0).any(axis=(1,2)).sum()), winningBatches=int((data>0).any(axis=2).sum()))
    return dict(raw759=base,raw10=raw,controls=refs,cases=result,
        uniqueFinals=dict(min=min(uniques),avg=float(np.mean(uniques)),max=max(uniques))),controls,repeat


def rank(x):
    return sum(x["finalFirstDraws"]), x["final"][0], x["finalTotal"], -x["id"]


def early_rank(x):
    row=x["finalByPeriod"][0]
    return x["finalFirstDraws"][0], row[0], sum(row), -x["id"]


def shortlist(data):
    rows=data["cases"]
    choices={}
    for kind,selected in (
        ("전반 순위 상위",sorted(rows,key=early_rank,reverse=True)[:6]),
        ("전체 탐색 순위 상위",sorted(rows,key=rank,reverse=True)[:6]),
        ("전반 시드별 당첨 균형",[max(rows,key=lambda x:(sum(x["finalByPeriod"][0]),x["winningBatchesByPeriod"][0][2],-x["id"]))]),
        ("전체 최종 당첨 최대",[max(rows,key=lambda x:(x["finalTotal"],-x["id"]))]),
        ("전반 순위 방식별 후보",[max((x for x in rows if x["ranking"]==k),key=early_rank) for k in rankings]),
        ("전반 중간 압축 생략 최고",[max((x for x in rows if x["midPolicy"]==modes[6]),key=early_rank)]),
    ):
        for row in selected:
            choices.setdefault(row["id"],[]).append(kind)
    return sorted(choices),choices


def paired(repeated, controls, outcomes):
    total=outcomes.sum(axis=3)
    rng=np.random.default_rng(0x40000a7)
    weights=rng.multinomial(250,np.full(250,1/250),size=30000)
    scenarios=[]
    for control in (0,2):
        reference=controls[:,:,control].sum(axis=2)
        for i,row in enumerate(repeated["cases"]):
            delta=total[:,:,i]-reference
            scenarios.append((control,row["id"],delta.sum(axis=0),delta.mean(axis=1)))
    # One row per drawing. Within-round seeds never become independent draws.
    sampled=weights@np.column_stack([r[3] for r in scenarios])/250
    alpha=.05/(2*len(scenarios))
    limits=np.quantile(sampled,[alpha,1-alpha],axis=0).T
    return [dict(id=id_,baseline=control,finalDeltaBySeed=byseed.tolist(),delta=float(values.mean()),
                 adjustedInterval=interval.tolist())
        for (control,id_,byseed,values),interval in zip(scenarios,limits,strict=True)]


def row(x):
    return (f'{x["id"]:05d} | {x["ranking"]} | {x["scope"]} | 12,000→{x["firstSize"]}→{x["midSize"]}→10 | '
            f'{x["midPolicy"]} / {x["finalPolicy"]} | 압축 5등 이상 합 {sum(x["first"])}→{sum(x["mid"])}→{x["finalTotal"]} | '
            f'최종 5·4·3·2·1등 {x["final"][::-1]}')


def report(out, search, repeated, pairs):
    lines=["10번 원본으로 40,000개 압축 케이스 비교","",
        "1001~1250회, 각 회차 직전까지만 학습 입력. 10번 원본과 그 시드는 같은 회차의 40,000개 모두에서 고정했다.",
        "순위 5종 × 첫 압축 범위 10종 × 크기 10종 × 중간 선택 8종 × 최종 선택 10종.",
        "기준 759번+1329번, 보존한 10번+1329번, 균등 무작위를 함께 비교했다.",
        "기준 시드 3개로 전체를 채점하고 고정 후보만 다른 시드 3개로 검증했다. 평가 회차는 동일하다.",""]
    for title,data in (("기준 시드",search),("새 시드",repeated)):
        lines.append(title)
        for key in ("raw759","raw10"):
            v=data[key]
            lines.append(f'{key} | 회차당 5등 이상 평균 {v["avg"]:.3f} | 5·4·3·2·1등 {v["grades"][::-1]}')
        for name,v in data["controls"].items():
            lines.append(f'{name} | 최종 5·4·3·2·1등 {v["final"][::-1]} | 합 {v["finalTotal"]}')
        sorted_cases=sorted(data["cases"],key=rank,reverse=True)
        lines.extend(map(row,sorted_cases[:12] if data is search else sorted_cases))
        lines.append("")
    lines.append("새 시드 회차당 최종 당첨 차이의 다중 비교 보정 구간")
    for x in pairs:
        name="759번+1329번" if x["baseline"]==0 else "10번+1329번"
        lines.append(f'{x["id"]:05d} | {name} 대비 {x["delta"]:+.4f} | {x["adjustedInterval"]}')
    lines.extend(["","전체 40,000개 케이스",*map(row,search["cases"])])
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    ref=json.loads((REF/"summary.json").read_text())
    assert ref["status"]=="complete"
    assert [sha(REF/f"search-{i}.jsonl.gz") for i in range(3)]==ref["logs"]["search"]
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    ancestor=previous["previous"]["previous"]["old"]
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
                (tmp/"driver_20000.cpp").write_text(source.replace("int main() {","int review_20000_main() {"))
            elif name.endswith((".cpp",".hpp")):
                (tmp/name).write_bytes(archive.read(name))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as archive:
        for file in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            archive.write(file,file.name)
    save(out/"plan.json",dict(draws=[1001,1250],inputCutoff="T-1",earlyThrough=1175,caseCount=len(cases),
        inputSha256=manifest["inputSha256"],sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),
        searchSalts=salts, repeatSalts=fresh,raw="20,000-case experiment raw 10, retain 11400 from base 1218",
        retainedComparison="10번 원본 + 기존 1329번 압축", currentComparison="759번 원본 + 기존 1329번 압축",
        dimensions=dict(rankings=rankings,scopes=scopes,widths=sizes,offsets=offsets,middleTrims=ordinary_mid,middle=modes,final=finals),
        shortlist="Early top six, all-round top six, early highest prize totals, all-round highest prize totals, early top per rank and early top without middle compression.",
        ordering=["final first distinct draws","final first count","total final prizes","case id"],
        uncertainty="Repeated historical outcomes. 30000 paired bootstrap draws with family-wise correction for all frozen comparisons."))
    with ProcessPoolExecutor(max_workers=3) as pool:
        search_logs=[f.result() for f in [pool.submit(one,i,binary,out,refs,None) for i in range(3)]]
        searched,_,_=summarize(search_logs,None)
        assert searched["raw10"]["grades"]==ref["searchRaw"][9]["grades"]
        assert searched["controls"]["10번+1329번"]["final"]==ref["searchBaseline"]["raw10With1329"]
        assert searched["controls"]["759번+1329번"]["final"]==ref["searchBaseline"]["final"]
        frozen,reasons=shortlist(searched)
        save(out/"finalists.json",dict(ids=frozen,reasons=reasons,searchLogs=[sha(p) for p in search_logs]))
        freeze_hash=sha(out/"finalists.json")
        print(f"40,000개 전체 채점 완료. 후보 {len(frozen)}개를 고정해 새 시드로 확인합니다.",flush=True)
        repeat_logs=[f.result() for f in [pool.submit(one,i,binary,out,refs,[x-1 for x in frozen]) for i in range(3)]]
    assert sha(out/"finalists.json")==freeze_hash
    repeated,controls,outcomes=summarize(repeat_logs,[x-1 for x in frozen])
    confidence=paired(repeated,controls,outcomes)
    report(out,searched,repeated,confidence)
    order=sorted(searched["cases"],key=rank,reverse=True)
    first_counts=[x["final"][0] for x in searched["cases"]]
    save(out/"summary.json",dict(status="complete",caseCount=len(cases),searchBatches=750*len(cases),
        repeatBatches=750*len(frozen),independentlyAuditedSearchCases=len(cases),frozenHash=freeze_hash,
        sourceSha256=sha(out/"source.zip"),logs=dict(search=[sha(p) for p in search_logs],repeat=[sha(p) for p in repeat_logs]),
        searchTop=order[:20],searchHighestTotal=max(order,key=lambda x:x["finalTotal"]),
        searchFirstDistribution={str(k):first_counts.count(k) for k in sorted(set(first_counts))},
        search={k:v for k,v in searched.items() if k!="cases"},repeat=repeated,paired=confidence))


if __name__=="__main__":
    output=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    output.mkdir()
    print(output,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-raw10-40000-") as tmp:
        try:
            run(output,Path(tmp))
        except BaseException:
            save(output/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
