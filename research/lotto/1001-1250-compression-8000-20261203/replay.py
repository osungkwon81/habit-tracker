"""Compare 8,000 forward-only compression configurations on eight fixed source pools."""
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
EARLIER=ROOT.parent/"1001-1250-raw-final10-2000-20261203"
REF=EARLIER/"run-20261203T114451Z-3b2f40c4"
old=runpy.run_path(str(EARLIER/"replay.py"))
base,engine,salts,sha,save,start,send,mask,grade_final=(old[k] for k in
    ("base","engine","salts","sha","save","start","send","mask","grade_final"))
reference_paths=(REF,*old["ref_paths"])
sources=("759번","405번","230번","988번","1218번","현재 앱 원본","749번","248번")
rankings=("균등 난수 순위","과거 5등 이상 적중","원본 간 공통 조합","원본 안의 드문 세 번호","최근 52회 상위 적중")
scopes=("점수 순위의 연속 구간","점수를 10구간으로 나눈 표본","번호 합계별 표본","핵심 번호 개수별 표본","원본 전체에서 일정 간격 추출")
shortlist_sizes=(40,48,56,64,72,80,88,96)
offsets=(0,24,64,128,260,520,1040,2080)
selectors=("후보 순서대로 10게임","최대 번호 겹침 최소화","반복 번호쌍 최소화","반복 세 번호 최소화","미사용 번호 우선")
cases=[(s,r,c,i,p) for s in sources for r in rankings for c in scopes for i in range(8) for p in selectors]
root_count=len(sources)
prize_base=11
top_three_base=prize_base**3


def unpack(packed):
    number=packed//2
    result=[]
    for _ in range(5):
        number,count=divmod(number,prize_base)
        result.append(count)
    assert not number
    return result


def archives(rep):
    return [gzip.open(reference_paths[0]/f"seed-{rep}.jsonl.gz","rt"),*[
        (p/f"seed-{rep}.jsonl").open() for p in reference_paths[1:]]]


def run_seed(rep,binary,out,refs):
    audited=set()
    fname=out/f"seed-{rep}.jsonl.gz"
    with ExitStack() as stack:
        proc=start(stack,[binary])
        archives_in=[stack.enter_context(f) for f in archives(rep)]
        log=stack.enter_context(gzip.open(fname,"xt",compresslevel=3))
        for r,raw_line,previous_line,merge_line,app_line in zip(refs,*archives_in,strict=True):
            draw=r["draw"]
            seed=(0x541936faa08b+draw*1000003)^salts[rep]
            send(proc," ".join(map(str,(draw,rep,seed,*r["panels"],*r["past"])))+"\n")
            assert proc.stdout.readline().split()==["READY",str(draw),str(rep)]
            raw,previous,merge,app=map(json.loads,(raw_line,previous_line,merge_line,app_line))
            assert all(p["draw"]==draw and p["rep"]==rep and p["historyThrough"]==draw-1 for p in (raw,previous,merge,app))
            hashes=[proc.stdout.readline().strip() for _ in sources]
            assert len(set(hashes))==root_count and all(len(h)==64 for h in hashes)
            for i,h in {1:merge["orderedPoolHashes"][404],2:previous["orderedPoolHashes"][229],
                        5:app["sources"]["hedge"]["cases"]["40_fair"]["hash"],
                        6:merge["orderedPoolHashes"][748]}.items():
                assert hashes[i]==h,(draw,rep,sources[i])
            commitment,unique=proc.stdout.readline().split()
            assert len(commitment)==64 and 0<int(unique)<=8000
            winning=r["winning"];main=mask(winning[:6]);bonus=mask(winning[6:])
            send(proc,f"{draw} {main} {bonus}\n")
            baseline=[base["line"](proc,6) for _ in sources]
            previous_final=[base["line"](proc,6) for _ in range(3)]
            expected=[raw["counts"][758][:5],previous["references"][3][1:],previous["counts"][229][1:],
                      raw["counts"][987][:5],raw["counts"][1217][:5],previous["references"][0][1:],
                      previous["references"][4][1:],previous["references"][2][1:]]
            assert all(sum(v)==12000 for v in baseline)
            assert [g[1:] for g in baseline]==expected
            assert [f[1:] for f in previous_final]==[raw["counts"][i][5:] for i in (758,987,1217)]
            packed=[value for _ in sources for value in base["line"](proc,1000)]
            assert len(packed)==len(cases)
            check_count=base["line"](proc,1)[0]
            witnesses=[]
            for _ in range(check_count):
                i,n,*games=map(int,proc.stdout.readline().split())
                short=games[:n]
                final=games[n:]
                assert n==shortlist_sizes[cases[i][3]] and len(final)==len(set(final))==10 and len(short)==len(set(short))
                assert set(final).issubset(short) and all(m.bit_count()==6 and m.bit_length()<=45 for m in short)
                assert grade_final(final,winning)[1:]==unpack(packed[i]) and bool(packed[i]&1)==(main in short)
                audit=i%3==rep and (37*i+17+rep*23)%250==draw-1001
                if audit:
                    audited.add(i)
                if sum(unpack(packed[i])[:3]):
                    top=[]
                    for m in final:
                        rank=grade_final([m],winning).index(1)
                        if 1<=rank<=3:
                            top.append(dict(rank=rank,numbers=[n for n in range(1,46) if m>>(n-1)&1]))
                    witnesses.append(dict(id=i+1,top=top))
            log.write(json.dumps(dict(draw=draw,historyThrough=draw-1,rep=rep,raw=baseline,rawHashes=hashes,
                previousFinal=previous_final,counts=packed,uniqueFinalTen=int(unique),commitment=commitment,witnesses=witnesses),
                separators=(",",":"))+"\n")
            if rep==0 and draw%25==0:
                log.flush()
                print(f"기준 시드 {draw}회차까지 8,000개 압축 방식 채점",flush=True)
        proc.stdin.close()
        assert proc.wait()==0 and len(audited)==sum(i%3==rep for i in range(len(cases)))
    return fname


def summarize(paths):
    raw=[[0]*5 for _ in sources]
    raw_first_rounds=[set() for _ in sources]
    raw_400=[[0]*3 for _ in sources]
    raw_mean_by_seed=[[0]*3 for _ in sources]
    previous=[[0]*5 for _ in range(3)]
    total=[[0]*5 for _ in cases]
    seed_total=[[0]*3 for _ in cases]
    shortlist_hits=[0]*len(cases)
    shortlist_rounds=[0]*len(cases)
    final_rounds=[0]*len(cases)
    draw_counts_by_rank=[[0]*5 for _ in cases]
    when_raw_first=[[0]*5 for _ in cases]
    reference_events=[[] for _ in sources]
    witness_events={}
    unique=[]
    last=1000
    cache={}
    valid_digests=set()
    with ExitStack() as stack:
        streams=[stack.enter_context(gzip.open(p,"rt")) for p in paths]
        for draw,lines in enumerate(zip(*streams,strict=True),1001):
            last=draw
            group=[json.loads(x) for x in lines]
            assert [r["rep"] for r in group]==[0,1,2] and all(r["draw"]==draw and r["historyThrough"]==draw-1 for r in group)
            for rep,r in enumerate(group):
                unique.append(r["uniqueFinalTen"])
                valid_digests.add(r["commitment"])
                for source,counts in enumerate(r["raw"]):
                    for g,v in enumerate(counts[1:]):
                        raw[source][g]+=v
                    raw_mean_by_seed[source][rep]+=sum(counts[1:])
                    raw_400[source][rep]+=counts[5]>=400
                    if counts[1]:
                        raw_first_rounds[source].add(draw)
                        reference_events[source].append(dict(draw=draw,seed=rep,fifth=counts[5],fifthOrBetter=sum(counts[1:])))
                for accumulator,counts in zip(previous,r["previousFinal"],strict=True):
                    for g,v in enumerate(counts[1:]):
                        accumulator[g]+=v
                for w in r["witnesses"]:
                    witness_events.setdefault(w["id"],[]).append(dict(draw=draw,seed=rep,top=w["top"]))
            for i,records in enumerate(zip(*(r["counts"] for r in group),strict=True)):
                source=i//1000
                had_short=False
                won=False
                flag=0
                for rep,packed in enumerate(records):
                    grades=cache.get(packed)
                    if grades is None:
                        grades=unpack(packed)
                        cache[packed]=grades
                    prize_count=sum(grades)
                    assert prize_count<=10 and grades[0]<=(packed&1)<=group[rep]["raw"][source][1]
                    shortlist_hits[i]+=packed&1
                    had_short|=bool(packed&1)
                    won|=prize_count>0
                    seed_total[i][rep]+=prize_count
                    for rank,v in enumerate(grades):
                        total[i][rank]+=v
                        if v:
                            flag|=1<<rank
                    if group[rep]["raw"][source][1]:
                        for rank,v in enumerate(grades):
                            when_raw_first[i][rank]+=v
                shortlist_rounds[i]+=had_short
                final_rounds[i]+=won
                for rank,count in enumerate(draw_counts_by_rank[i]):
                    draw_counts_by_rank[i][rank]=count+bool(flag>>rank&1)
    assert last==1250 and len(valid_digests)==750
    refs={}
    for j,s in enumerate(sources):
        refs[s]=dict(rawRankCounts=raw[j],rawFirstDistinctDraws=len(raw_first_rounds[j]),
                     rawMeanFifthOrBetter=sum(raw[j])/750,meanBySeed=[v/250 for v in raw_mean_by_seed[j]],
                     exactFifth400plusBySeed=raw_400[j],rawFirstEvents=reference_events[j])
    recorded=[]
    for i,(source,r,c,k,p) in enumerate(cases):
        matches=witness_events.get(i+1,[])
        assert [sum(w["rank"]==rank for event in matches for w in event["top"]) for rank in range(1,4)]==total[i][:3]
        recorded.append(dict(id=i+1,source=source,ranking=r,shortlistScope=c,shortlistSize=shortlist_sizes[k],
            rankingStart=offsets[k] if c==scopes[0] else None,configIndex=k+1,finalSelector=p,
            rawFirst=refs[source]["rawRankCounts"][0],rawMeanFifthOrBetter=refs[source]["rawMeanFifthOrBetter"],
            shortlistFirst=shortlist_hits[i],shortlistFirstDistinctDraws=shortlist_rounds[i],
            finalRankCounts=total[i],finalWinnerRounds=final_rounds[i],finalRankDistinctDraws=draw_counts_by_rank[i],
            finalMeanFifthOrBetter=sum(total[i])/750,finalMeanBySeed=[v/250 for v in seed_total[i]],
            bestFinalRank=next((r+1 for r,n in enumerate(total[i]) if n),None),
            finalGradesWhenRawContainsFirst=when_raw_first[i],finalTopThreeWitnesses=matches))
    return dict(references=refs,previousFinalTen=dict(zip(("759번","988번","1218번"),previous)),
                distinctUnorderedFinalTenPerDrawSeed=dict(min=min(unique),mean=mean(unique),max=max(unique)),cases=recorded)


def report(out,s):
    def row(x):
        return (f'{x["id"]:04d} | {x["source"]} | {x["ranking"]} | {x["shortlistScope"]} {x["shortlistSize"]}개 | '
                f'설정 {x["configIndex"]} | {x["finalSelector"]} | 원본 1등 {x["rawFirst"]} | '
                f'압축 1등 {x["shortlistFirst"]} | 최종 1~5등 {x["finalRankCounts"]} | '
                f'원본 평균 5등 이상 {x["rawMeanFifthOrBetter"]:.3f} | 최종 합계 {sum(x["finalRankCounts"])}')
    def key(x):
        return (-(x["bestFinalRank"] or 6),*x["finalRankCounts"],x["rawMeanFifthOrBetter"])
    lines=["압축 8,000개 케이스 및 최종 10게임",
           "8개 원본별 12,000개 조합을 고정하고 1,000가지 압축·최종 선택 조합을 적용했다.",
           "1001~1250회. 시드 세 개는 같은 추첨 회차에서 반복했고, 1등 건수는 회차와 시드 쌍을 센다.",
           "시드와 순위·압축·최종 선택은 정답을 보기 전에 고정했다. 원본 평균은 동일 회차에서 1~5등 게임 수를 센 값.",
           "한 원본을 사용하는 1,000개 설정의 원본 평균은 같은 수치다. 이전에도 탐색한 과거 회차다.",
           "", "원본 비교"]
    for name,r in s["references"].items():
        lines.append(f'{name} | 1등 {r["rawRankCounts"][0]}건 | 5등 이상 평균 {r["rawMeanFifthOrBetter"]:.3f}게임')
    for title,chosen,keyfn in [
        ("최종 최고 등수",s["cases"],key),
        ("759번만 비교",list(filter(lambda x:x["source"]=="759번",s["cases"])),key),
        ("최종 5등 이상 최다",s["cases"],lambda x:(sum(x["finalRankCounts"]),key(x))),
        ("압축 단계 1등 최다",s["cases"],lambda x:(x["shortlistFirst"],x["finalRankCounts"][0],x["rawMeanFifthOrBetter"]))]:
        lines.extend(["",title,*map(row,sorted(chosen,key=keyfn,reverse=True)[:10])])
    lines.extend(["","전체 8,000개 케이스",*map(row,s["cases"])])
    (out/"결과.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")


def run(out,tmp):
    refs={}
    for path in reference_paths:
        summary=json.loads((path/"summary.json").read_text())
        assert summary["status"]=="complete"
        ending=".jsonl.gz" if path==REF else ".jsonl"
        assert [sha(path/f"seed-{r}{ending}") for r in range(3)]==summary["seedLogHashes"]
        refs[path.name]=sha(path/"summary.json")
    assert sha(REF/"source.zip")==json.loads((REF/"plan.json").read_text())["sourceSha256"]
    history,manifest=old["prior"]["third"]["inputs"]()
    masks=[mask(draw[:6]) for draw in engine["load_draws"]()]
    for r in history:
        t=r["draw"]
        r["past"]=masks[t-313:t-1][::-1]
        assert len(r["past"])==312 and r["past"][:52][::-1]==r["recent"]
    with zipfile.ZipFile(REF/"source.zip") as archive:
        for n in archive.namelist():
            if n in ("driver.cpp","replay.py"):continue
            if n.endswith((".cpp",".hpp")):(tmp/n).write_bytes(archive.read(n))
        prior_src=archive.read("driver.cpp").decode()
        assert prior_src.count("int main() {")==1
        (tmp/"raw_final_driver.cpp").write_text(prior_src.replace("int main() {","int raw_final_driver_main() {"))
    binary=tmp/"driver"
    subprocess.run(["clang++","-O3","-std=c++17","-I",str(tmp),str(ROOT/"driver.cpp"),"-o",str(binary)],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for file in (ROOT/"driver.cpp",ROOT/"replay.py",*sorted(tmp.glob("*.cpp")),*sorted(tmp.glob("*.hpp"))):
            z.write(file,file.name)
    save(out/"plan.json",dict(draws=[1001,1250],cutoff="T-1",seeds=salts,inputSha256=manifest["inputSha256"],
        sourceSha256=sha(out/"source.zip"),binarySha256=sha(binary),referenceSummaryHashes=refs,
        metrics="fixed source average grade 1–5, jackpot through initial/shortlist/final, ordered final ranks",
        design="8 fixed raw pools × 5 ranking signals × 5 compression scopes × 8 fixed size/position configurations × 5 final selection rules",
        validation="baseline grade counts every draw, ordered SHA where saved; 8000 independently checked complete finalist sets and all new final top-three events",
        cases=[dict(id=i+1,source=s,ranking=r,shortlistScope=c,shortlistSize=shortlist_sizes[k],
                    rankingStart=offsets[k] if c==scopes[0] else None,configIndex=k+1,selector=p)
               for i,(s,r,c,k,p) in enumerate(cases)]))
    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs=[workers.submit(run_seed,rep,binary,out,history) for rep in range(3)]
        logs=[f.result() for f in jobs]
    summary=summarize(logs)
    summary.update(status="complete",compressionCases=8000,rawPoolKinds=8,distinctDraws=250,seedCount=3,
        independentlyCheckedFinalTen=8000,finalTenInstances=6000000,finalTicketsGraded=60000000,seedLogHashes=[sha(p) for p in logs])
    save(out/"summary.json",summary)
    report(out,summary)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-compression-8000-") as temp:
        try:
            run(out,Path(temp))
        except BaseException:
            save(out/"failure.json",dict(status="incomplete",error=traceback.format_exc()))
            raise
