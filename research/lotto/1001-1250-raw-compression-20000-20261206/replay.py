"""Compare 20,000 pairs of raw generation and compression, including the exact 8858 transfer."""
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
PARENT = ROOT.parent / "1001-1250-raw-compression-10000-20261206"
REF = PARENT / "run-20261206T121754Z-ef20cc94"
previous = runpy.run_path(str(PARENT / "replay.py"))
base, engine, salts, sha, save, start, send, mask, grade_final, decode = (
    previous[k] for k in ("base", "engine", "salts", "sha", "save", "start", "send", "mask", "grade_final", "decode"))
fresh = tuple(int.from_bytes(hashlib.sha256(f"lotto-20000-cross-8858-20261206-{i}".encode()).digest()[:8], "big") for i in range(3))
assert len(set((*salts, *fresh, *previous["fresh"], *previous["previous"]["fresh_salts"]))) == 12
families = (*previous["families"], "10번과 균등 보충", "10번과 759계열 보충", "10번과 23계열 보충",
            "10번의 핵심 번호 구성 완화", "23번과 10·759계열 보충")
old_keeps = previous["keeps"]
new_keeps = (6600, 7800, 9000, 10200, 11400)
scopes = ("8858번의 두 순위 교차", "두 순위 중간 구간 이동", "두 순위 뒤쪽 교차",
          "홀수 개수와 합계별 추출", "전체 순위 등간격 표본", "세 순위 조합 교차",
          "전 구간에서 176개", "핵심 개수와 합계별 순환", "원본 무작위 구간 512개", "원본 무작위 구간 768개")
sizes = (88, 88, 88, 88, 88, 112, 176, 264, 512, 768)
modes = ("중간 압축 생략", "8개 순위 구간 표본", "전체 순위 등간격 압축", "드문 번호와 기간 균형",
         "번호 합계 12구간 순환")
trims = (768, 24, 40, 64, 128)
finals = ("무작위 10개", "열 구간별 한 게임", "반복 번호쌍과 순위 보정", "최대 겹침과 번호 커버리지",
          "한두 번호 공유 및 과도한 겹침 억제", "번호쌍 분산 5개와 번호 커버리지 5개",
          "세 번호 겹침 및 앞뒤 순위 교차", "등간격 순위 고정")
cases = [(f,k,i,m,j) for f in range(10) for k in range(5) for i in range(10) for m in range(5) for j in range(8)]
assert len(set(cases)) == 20000
raw_count = 50
transfer = 3602
exact_8858 = 8802

def kept(family, index):
    return (old_keeps if family < 5 else new_keeps)[index]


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
            assert 0 < int(unique) <= count and len(raw_hashes) == raw_count and all(len(h) == 64 for h in [base_hash, commit, *raw_hashes])
            winning = ref["winning"]
            send(proc, f"{t} {mask(winning[:6])} {mask(winning[6:])}\n")
            bench = base["line"](proc, 18)
            if old:
                old = json.loads(old)
                assert old["draw"] == t and old["seed"] == rep
                assert old["rawHashes"] == raw_hashes[:25] and old["bench"] == bench[:17]
            raw = base["line"](proc, raw_count * 5)
            if old:
                assert old["raw"] == raw[:125]
            first = list(map(int, proc.stdout.readline().split()))
            mids = list(map(int, proc.stdout.readline().split()))
            packed = base["line"](proc, count*3)
            if old:
                assert packed[3*(exact_8858-1)+2] == old["packed"][3*(8858-1)+2]
                first_index, mid_index = packed[3*(exact_8858-1):3*(exact_8858-1)+2]
                old_first, old_mid = old["packed"][3*(8858-1):3*(8858-1)+2]
                assert first[first_index*5:first_index*5+5] == old["first"][old_first*5:old_first*5+5]
                assert mids[mid_index*5:mid_index*5+5] == old["mid"][old_mid*5:old_mid*5+5]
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
                label = "20,000개 전체" if search else "고정 후보 새 시드"
                print(f"{label} {t}회차까지 완료", flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(audits) == (sum(i % 3 == rep for i in actual_ids) if search else count)
    return result_path


def summarize(logs, ids):
    full = ids is None
    ids = list(range(len(cases))) if full else ids
    n = len(ids)
    by_pool = np.array(ids)//400
    rs = np.zeros((250,3,raw_count,5),dtype=np.int32)
    bs = np.zeros((250,3,6,5),dtype=np.int32)
    fs = np.zeros((n,3,5),dtype=np.int32)
    stages = np.zeros((n,2,5),dtype=np.int32)
    confirmed = np.zeros((n,2,5),dtype=np.int32)
    first_draws = np.zeros((n,2),dtype=np.int32)
    won_draws = np.zeros(n,dtype=np.int32)
    data = None if full else np.zeros((250,3,n,5),dtype=np.int32)
    uniques = []
    commits = set()
    witnesses = {}
    with ExitStack() as stack:
        generation = [stack.enter_context(gzip.open(p,"rt")) for p in logs]
        for t,lines in enumerate(zip(*generation,strict=True)):
            draw = 1001+t
            rows = [json.loads(line) for line in lines]
            assert [(row["draw"],row["seed"]) for row in rows] == [(draw,rep) for rep in range(3)]
            raw = np.array([r["raw"] for r in rows],dtype=np.int32).reshape(3,raw_count,5)
            rs[t] = raw
            for rep,row in enumerate(rows):
                commits.add(row["commit"])
                uniques.append(row["unique"])
                controls = np.array(row["bench"],dtype=np.int32)
                bs[t,rep,:3] = controls[:15].reshape(3,5)
                bs[t,rep,3:] = decode(controls[15:])
                for id_,grades in row["top"].items():
                    witnesses.setdefault(int(id_),[]).append(dict(draw=draw, seed=rep, grades=grades))
            pack = np.array([r["packed"] for r in rows],dtype=np.int32).reshape(3,n,3)
            a = np.stack([np.array(row["first"],dtype=np.int32).reshape(-1,5)[pk[:,0]] for row,pk in zip(rows,pack,strict=True)])
            b = np.stack([np.array(row["mid"],dtype=np.int32).reshape(-1,5)[pk[:,1]] for row,pk in zip(rows,pack,strict=True)])
            f = decode(pack[:,:,2])
            assert (f.sum(axis=2)<=10).all() and (f<=b).all() and (b<=a).all() and (a<=raw[:,by_pool]).all()
            fs += f.transpose(1,0,2)
            stages[:,0] += a.sum(axis=0)
            stages[:,1] += b.sum(axis=0)
            period = int(draw>1175)
            confirmed[:,period] += f.sum(axis=0)
            first_draws[:,period] += (f[:,:,0]>0).any(axis=0)
            won_draws += (f>0).any(axis=(0,2))
            if data is not None:
                data[t] = f
    assert len(uniques)==len(commits)==750

    def raw_summary(values):
        all_games = values.sum(axis=-1)
        return dict(grades=values.sum(axis=(0,1)).tolist(), avg=float(all_games.mean()), median=float(np.median(all_games)),
                    earlyAverage=float(all_games[:175].mean()), avgBySeed=all_games.mean(axis=0).tolist(),
                    fifth400=int((values[:,:,4]>=400).sum()), fifthToFirst400=int((all_games>=400).sum()),
                    fifthToFirstBelow200=int((all_games<200).sum()), distinctFirst=int((values[:,:,0]>0).any(axis=1).sum()))
    by_raw = [dict(rawId=i+1,family=families[i//5],keep=kept(i//5,i%5),**raw_summary(rs[:,:,i])) for i in range(raw_count)]
    baseline = dict(raw=raw_summary(bs[:,:,0]), first=bs[:,:,1].sum(axis=(0,1)).tolist(),
                    mid=bs[:,:,2].sum(axis=(0,1)).tolist(), final=bs[:,:,3].sum(axis=(0,1)).tolist(),
                    finalBySeed=bs[:,:,3].sum(axis=0).tolist(), raw10With1329=bs[:,:,5].sum(axis=(0,1)).tolist(), uniform=bs[:,:,4].sum(axis=(0,1)).tolist(),
                    uniformBySeed=bs[:,:,4].sum(axis=0).tolist(),
                    firstEvents=[[int(t+1001),int(rep)] for t,rep in np.argwhere(bs[:,:,3,0]>0)])
    results=[]
    for i,id_ in enumerate(ids):
        fam,k,a,b,c = cases[id_]
        raw = by_raw[id_//400]
        final = fs[i].sum(axis=0).tolist()
        found = witnesses.get(id_+1,[])
        assert [sum(w["grades"][r] for w in found) for r in range(3)]==final[:3]
        results.append(dict(id=id_+1, rawId=raw["rawId"], family=families[fam], keep=kept(fam,k),
            firstScope=scopes[a], firstSize=sizes[a], midPolicy=modes[b], midSize=min(sizes[a],trims[b]), finalPolicy=finals[c],
            rawAverage=raw["avg"], rawEarlyAverage=raw["earlyAverage"], rawFirst=raw["grades"][0],
            first=stages[i,0].tolist(), mid=stages[i,1].tolist(), final=final, finalTotal=sum(final),
            finalBySeed=fs[i].tolist(), finalByPeriod=confirmed[i].tolist(), finalFirstDraws=first_draws[i].tolist(),
            winsByDistinctDraw=int(won_draws[i]), top=found))
    return dict(raw=by_raw, baseline=baseline, cases=results,
                uniqueFinals=dict(min=min(uniques), avg=float(np.mean(uniques)), max=max(uniques))), rs, bs, data


def overall(x):
    return sum(x["finalFirstDraws"]), x["final"][0], x["finalTotal"], x["rawAverage"], -x["id"]


def early(x):
    counts=x["finalByPeriod"][0]
    return x["finalFirstDraws"][0], counts[0], sum(counts), x["rawEarlyAverage"], -x["id"]


def shortlist(data):
    rows=data["cases"]
    by_family=[max((x for x in rows if x["family"]==s),key=early) for s in families]
    most_wins=max(rows,key=lambda x:(sum(x["finalByPeriod"][0]), x["rawEarlyAverage"],-x["id"]))
    raw_best=max(data["raw"],key=lambda x:x["earlyAverage"])["rawId"]
    raw_pick=max((x for x in rows if x["rawId"]==raw_best),key=early)
    early_top=sorted(rows,key=early,reverse=True)[:6]
    full_top=sorted(rows,key=overall,reverse=True)[:4]
    reasons={transfer:["10번 원본과 8858번 압축 직접 교차"],exact_8858:["8858번 보존 비교"]}
    for label,items in (("전반 상위",early_top),("원본 계열별 전반 1위",by_family),
                         ("전반 최종 당첨 최다",[most_wins]),("전반 원본 평균 최고",[raw_pick]),("전체 탐색 상위",full_top)):
        for x in items:
            reasons.setdefault(x["id"],[]).append(label)
    return sorted(reasons), reasons


def comparison(repeat, raw, baseline, final):
    draw_count = 250
    rng = np.random.default_rng(0x7821691342)
    samples=rng.multinomial(draw_count,np.full(draw_count,1/draw_count),size=30000)
    output=[]
    total=final.sum(axis=3)
    ref=baseline[:,:,3].sum(axis=2)
    for i,x in enumerate(repeat["cases"]):
        raw_games=raw[:,:,x["rawId"]-1].sum(axis=2)
        raw_ref=baseline[:,:,0].sum(axis=2)
        diffs=np.column_stack([(raw_games-raw_ref).mean(axis=1),(total[:,:,i]-ref).mean(axis=1)])
        distribution=samples@diffs/draw_count
        alpha=.05/(4*len(repeat["cases"]))
        bounds=np.quantile(distribution,[alpha,1-alpha],axis=0).T
        output.append(dict(id=x["id"], rawChange=float(diffs[:,0].mean()), finalChange=float(diffs[:,1].mean()),
            rawInterval=bounds[0].tolist(), finalInterval=bounds[1].tolist(),
            finalDiffBySeed=(total[:,:,i]-ref).sum(axis=0).tolist()))
    return output


def one_line(x):
    return (f'{x["id"]:05d} | 원본 {x["rawId"]:02d} {x["family"]} {x["keep"]}게임 유지 | '
            f'{x["firstScope"]} > {x["midPolicy"]} > {x["finalPolicy"]} | 12000→{x["firstSize"]}→{x["midSize"]}→10 | '
            f'원본 평균 {x["rawAverage"]:.2f} | 압축 5등 이상 합 {sum(x["first"])}→{sum(x["mid"])}→{x["finalTotal"]} | '
            f'최종 1·2·3·4·5등 {x["final"]}')


def write_report(out,search,repeat,paired):
    lines=["원본과 압축 20,000개 로또 실험", "",
        "1001~1250회, 추첨 전 T-1까지 입력. 50개 원본 × 10개 첫 압축 × 5개 중간 압축 × 8개 최종 선택.",
        "같은 과거 회차를 기준 시드 3개와 새 시드 3개로 재생했다. 새 시드는 고정 후보에만 적용했다.",
        "기준 설정은 759번+1329번의 C++ 연구 재현. 앱 Kotlin의 실제 발급 번호는 별도다.",
        "8858번 압축을 원본 10번에 바로 적용한 조건은 03602번이다. 보존한 8858번의 새 실험 번호는 08802번이다.",
        "최종 등수는 1~5등 순이다. 중간 후보 수가 같으면 중간 압축을 생략한다.", "", "기준 시드 원본 순위"]
    for x in sorted(search["raw"],key=lambda x:x["avg"],reverse=True):
        lines.append(f'{x["rawId"]:02d} | {x["family"]} | {x["keep"]}게임 유지 | 평균 {x["avg"]:.2f} | 1~5등 {x["grades"]} | 5등 400장 이상 {x["fifth400"]}/750')
    for title,d in (("기준 시드",search),("새 시드",repeat)):
        v=d["baseline"]
        lines.extend(["",title+f' 기준 759+1329 | 원본 {v["raw"]["avg"]:.2f} | 압축·최종 {v["first"]}→{v["mid"]}→{v["final"]}',
                      title+f' 전체 균등 10게임 {v["uniform"]}', title+f' 원본 10번 + 기존 1329번 {v["raw10With1329"]}'])
        rows=sorted(d["cases"],key=overall,reverse=True)
        lines.extend(map(one_line, rows[:12] if d is search else rows))
    lines+=["","새 시드의 기존 방식 대비 차이와 다중 비교 보정 구간"]
    for x in paired:
        lines.append(f'{x["id"]:05d} | 원본 평균 차이 {x["rawChange"]:+.3f}, 구간 {x["rawInterval"]} | 최종 회차당 차이 {x["finalChange"]:+.4f}, 구간 {x["finalInterval"]}')
    lines+=["","전체 20,000개 케이스",*map(one_line,search["cases"])]
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    reference=json.loads((REF/"summary.json").read_text())
    assert reference["status"] == "complete"
    assert [sha(REF/f"search-{i}.jsonl.gz") for i in range(3)]==reference["logs"]["search"]
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    ancestor=previous["previous"]["old"]
    refs,manifest=ancestor["old"]["old"]["old"]["prior"]["third"]["inputs"]()
    draws=[mask(row[:6]) for row in engine["load_draws"]()]
    for r in refs:
        t=r["draw"]
        r["past"]=draws[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(REF/"source.zip") as z:
        for name in z.namelist():
            if name == "driver.cpp":
                driver=z.read(name).decode()
                assert driver.count("int main() {")==1
                (tmp/"driver_10000.cpp").write_text(driver.replace("int main() {","int review_10000_main() {"))
            elif name.endswith((".cpp",".hpp")):
                (tmp/name).write_bytes(z.read(name))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for src in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(src,src.name)
    save(out/"plan.json",dict(draws=[1001,1250], trainThrough="T-1", earlyThrough=1175, searchSalts=salts, repeatSalts=fresh,
        inputSha256=manifest["inputSha256"], sourceSha256=sha(out/"source.zip"), binarySha256=sha(binary),
        caseCount=20000, rawFamilies=families, retainedCounts=[old_keeps,new_keeps], firstScopes=scopes, firstSizes=sizes,
        referenceCases=dict(original8858=8858, reproduced8858=exact_8858, raw10With8858=transfer),
        midModes=modes, midSizes=trims, finalModes=finals, primary=["final first distinct draws","final first count","all final prizes","raw mean"],
        selection="First 175 historical rounds top 6, best of each raw family, best all-prize total, best raw average's best candidate; full-window exploration top 4. All fixed before new seeds.",
        inference="Same historical outcomes. Paired bootstrap on the draw rows, not the repeated seeds or individual tickets."))
    with ProcessPoolExecutor(max_workers=3) as workers:
        tasks=[workers.submit(one,i,binary,out,refs,None) for i in range(3)]
        searched=[task.result() for task in tasks]
        search,_,_,_=summarize(searched,None)
        top,why=shortlist(search)
        assert search["baseline"]["final"]==reference["searchBaseline"]["final"]
        remembered=next(x for x in reference["searchTop"] if x["id"]==8858)
        assert search["cases"][exact_8858-1]["final"]==remembered["final"]
        save(out/"finalists.json",dict(ids=top,reasons=why,searchLogHashes=[sha(p) for p in searched]))
        fixed=sha(out/"finalists.json")
        print(f"전체 채점 완료. 고정 후보 {len(top)}개를 새 시드로 비교합니다.",flush=True)
        tasks=[workers.submit(one,i,binary,out,refs,[x-1 for x in top]) for i in range(3)]
        repeated=[task.result() for task in tasks]
    assert sha(out/"finalists.json")==fixed
    repeat,raw,baseline,final=summarize(repeated,[x-1 for x in top])
    comparisons=comparison(repeat,raw,baseline,final)
    write_report(out,search,repeat,comparisons)
    order=sorted(search["cases"], key=overall, reverse=True)
    save(out/"summary.json",dict(status="complete", caseCount=20000, rawCount=raw_count, draws=250, searchedBatches=15000000,
        independentSearchCaseAudits=20000, rerunBatches=750*len(top), finalistSha256=fixed,
        logs=dict(search=[sha(p) for p in searched],repeat=[sha(p) for p in repeated]),
        searchBaseline=search["baseline"], searchRaw=search["raw"], searchTop=order[:20],
        searchFixed={str(i):search["cases"][i-1] for i in (transfer,exact_8858)},
        searchHighTotal=max(search["cases"],key=lambda x:x["finalTotal"]),
        searchFirstDistribution={str(k):sum(x["final"][0]==k for x in search["cases"])
            for k in sorted({x["final"][0] for x in search["cases"]})},
        searchUnique=search["uniqueFinals"], repeat=repeat, paired=comparisons))


if __name__=="__main__":
    output=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    output.mkdir()
    print(output,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-joint-20000-") as tmp:
        try:
            run(output,Path(tmp))
        except BaseException:
            save(output/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
