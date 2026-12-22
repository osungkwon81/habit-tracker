"""Separate construction, portfolio selection and source changes in a rolling 6/45 replay."""
import hashlib
import json
import os
import platform
import random
import runpy
import subprocess
import tempfile
import traceback
import zipfile
from collections import defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from uuid import uuid4

from portfolio_stats import structure, summarize


ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/"1001-1250-twenty-compressions-20261201"
REF = OLD/"run-20261201T133212Z-b41f7699"
old = runpy.run_path(str(OLD/"replay.py"))
sha, save, read, read_rows = (old[k] for k in ("sha","save","read","read_rows"))
engine, original, raw, weights = (old[k] for k in ("engine","original","raw","WEIGHTS"))
primary = "3.00"
direct = {"cyclic":"순환 차이 배열","core":"핵심 7개와 보완 3게임","grid":"5행 9열 격자",
          "exchange":"번호 교환으로 중복 감소","posterior":"과거 구간별 확률 추출"}
slates = {"triples":"서로 다른 세 번호 묶음 최대","concentrate":"게임 간 공통번호 최대",
          "downside":"모의추첨 하위 성적 방어","simultaneous":"집중 모의추첨의 동시 적중",
          "eras":"가장 약한 과거 구간 방어"}
nets = {"chain":"한 번호로 이어지는 사슬","star":"공통 두 번호를 둔 별",
        "paired":"세 번호를 공유하는 다섯 쌍","relay":"세네 번호로 잇는 릴레이",
        "quota":"45개 번호를 한두 번씩 배분"}
upstream = {"uniform":"균등 원본","strata":"전체 조합 순위를 나눈 층화 원본",
            "clusters":"12개 중심 주변 원본","crossover":"과거 두 회차에서 3개씩 섞은 원본",
            "subspace":"무작위 22개 번호 안의 원본"}
family = {**direct,**slates,**nets}
controls = {"native":"기존 앱","representatives":"이전 대표 조합","tournament":"이전 토너먼트","random":"같은 원본 무작위"}


def build(out,tmp):
    with zipfile.ZipFile(REF/"source.zip") as z:
        source = z.read("choose.cpp").decode()
    archived = source[source.index("Indices tournament("):source.index("Indices inverse(")]
    header = ("#include <algorithm>\n#include <vector>\n#include <cstdint>\nnamespace archived {\n"
              "using Indices=std::vector<int>; using Pool=std::vector<std::uint64_t>;\n"
              + archived + "}\n")
    (tmp/"tournament_archive.hpp").write_text(header)
    for name in ("choose","null"):
        subprocess.run(["clang++","-O3","-std=c++17","-I",tmp,ROOT/(name+".cpp"),"-o",tmp/name],check=True)
    files = ("choose.cpp","direct.hpp","matching.hpp","rawpools.hpp","network.hpp","slates.hpp",
             "null.cpp","portfolio_stats.py","replay.py")
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as z:
        for path in [*(ROOT/name for name in files),tmp/"tournament_archive.hpp"]:
            z.write(path,path.name)


def mask(numbers):
    return sum(1 << (n-1) for n in numbers)


def line(proc,size):
    row = list(map(int,proc.stdout.readline().split()))
    if len(row) != size:
        raise RuntimeError(f"expected {size} values, got {len(row)}")
    return row


def slots(proc,tickets):
    ix = line(proc,10)
    assert len(set(ix)) == 10 and all(0 <= i < len(tickets) for i in ix)
    return [tickets[i] for i in ix]


def record(games,draw,actual,raw_counts,old_union):
    winner, bonus = mask(actual[:6]), mask(actual[6:])
    grades = old["base"]["previous"]["grade"](games,winner,bonus)
    for m,g in zip(games,grades,strict=True):
        matches = sum(bool(m & (1 << (n-1))) for n in actual[:6])
        verify = (2 if m & bonus else 3) if matches == 5 else {6:1,4:4,3:5}.get(matches,0)
        assert verify == g and (not raw_counts or not g or raw_counts[g] > 0)
    return {"draw":draw,"games":games,"grades":grades,"rawCounts":raw_counts,"structure":structure(games,old_union)}


def start_request(proc,mode,draw,history,pool=None):
    msg = f"{mode} {draw}\n"+" ".join(map(str,history))+"\n"
    if pool is not None:
        msg += " ".join(map(str,pool))+"\n"
    original["bridge"]["send"](proc,msg)
    if proc.stdout.readline().split() != [mode,str(draw)]:
        raise RuntimeError(f"missing selector response for {mode}/{draw}")


def read_origin(proc,draw,history,ref,baseline,w):
    labels = original["trial"]["prior"]["trend"]["label_order"]([n-1 for n in ref["top15"]])
    pool = original["ordered_pool"](w,ref["poolSeed"],labels)
    assert len(pool) == 12000
    tickets = list(pool)
    start_request(proc,"P",draw,history,tickets)
    before = {name:line(proc,10) for name in direct}
    selected = {name:slots(proc,tickets) for name in family}
    assert slots(proc,tickets) == baseline["cases"][w]["tournament"]["games"]
    for name in controls:
        selected[name] = baseline["cases"][w][name]["games"]
    assert all(len(set(g))==10 and all(m in pool for m in g) for g in selected.values())
    return tickets, before, selected


def read_sources(proc,draw,history):
    start_request(proc,"U",draw,history)
    result = {}
    random_slots = random.Random(0xe11023+draw*1000003).sample(range(12000),10)
    for name in upstream:
        tickets = line(proc,12000)
        assert len(set(tickets)) == 12000 and all(m > 0 and m.bit_count()==6 and m.bit_length()<=45 for m in tickets)
        result[name] = tickets,slots(proc,tickets),[tickets[i] for i in random_slots]
    return result


def summarize_records(records):
    s = summarize(records)
    raw_counts = [r["rawCounts"] for r in records if r["rawCounts"]]
    if raw_counts:
        s["rawFifth500"] = sum(c[5]>=500 for c in raw_counts)
        s["rawFifthBelow200"] = sum(c[5]<200 for c in raw_counts)
        s["rawFifth400to500"] = sum(400<=c[5]<=500 for c in raw_counts)
    return s


def null_benchmark(exe, rows, observed):
    lines = []
    for row in rows:
        slots = [row["original"][primary][n]["games"] for n in family] + [row["sources"][n]["games"] for n in upstream]
        lines.append(str(row["draw"])+" "+" ".join(str(m) for batch in slots for m in batch))
    p = subprocess.run([exe],input="\n".join(lines)+"\n",text=True,capture_output=True,check=True)
    results = [list(map(int,line.split())) for line in p.stdout.splitlines()]
    assert len(results)==1024 and all(len(r)==3 for r in results)
    answer = {}
    for j,key in enumerate(("maximumHitRounds","armsWithHit","sumOfHitRounds")):
        values = sorted(r[j] for r in results)
        answer[key] = {"observed":observed[j],"simMean":sum(values)/len(values),
                       "simCentral95":[values[25],values[998]],"replicationsAtLeastObserved":sum(v>=observed[j] for v in values)}
    return answer


def finish(out,tmp,rows,old_balls,old_within):
    result = {"original":{},"sources":{},"unmapped":{},"sourceRandom":{},"mapping":{}}
    for w in weights:
        result["original"][w] = {}
        for n in {**family,**controls}:
            result["original"][w][n] = summarize_records([r["original"][w][n] for r in rows])
    for n in upstream:
        for key in ("sources","sourceRandom"):
            result[key][n] = summarize_records([r[key][n] for r in rows])
    for n in direct:
        result["unmapped"][n] = summarize_records([r["unmapped"][n] for r in rows])
        for w in weights:
            aligned = [(r["unmapped"][n],r["original"][w][n]) for r in rows]
            exact = sum(a==b for x,y in aligned for a,b in zip(x["games"],y["games"],strict=True))
            common = sum((a&b).bit_count() for x,y in aligned for a,b in zip(x["games"],y["games"],strict=True))
            direct_only = sum(any(0<g<=3 for g in x["grades"]) and not any(0<g<=3 for g in y["grades"]) for x,y in aligned)
            mapped_only = sum(any(0<g<=3 for g in y["grades"]) and not any(0<g<=3 for g in x["grades"]) for x,y in aligned)
            result["mapping"].setdefault(w,{})[n] = {"exactGames":exact,"meanCommonOfSix":common/2500,
                                                       "upperOnlyBefore":direct_only,"upperOnlyAfter":mapped_only}
    previous = [r["original"][primary]["tournament"] for r in rows]
    result["primary"] = {}
    for n in {**family,**upstream}:
        rec = [r["original"][primary][n] if n in family else r["sources"][n] for r in rows]
        result["primary"][n] = summarize(rec,previous)["paired"]
    candidates = [result["original"][primary][n] for n in family]+[result["sources"][n] for n in upstream]
    high = [s["highRounds"] for s in candidates]
    observed = [max(high),sum(x>0 for x in high),sum(high)]
    result["fairBenchmark"] = null_benchmark(tmp/"null",rows,observed)
    result["old20MeanBalls"] = {n:sum(vals)/len(vals) for n,vals in old_balls.items()}
    result["old20PairwiseIdenticalTickets"] = old_within/250
    overlaps = [sum(len(set(r["original"][primary][a]["games"]) & set(r["original"][primary][b]["games"]))
                    for a,b in combinations(family,2))/105 for r in rows]
    result["samePool15PairwiseIdenticalTickets"] = sum(overlaps)/len(rows)
    result["status"] = "complete"
    result["distinctDraws"] = len(rows)
    result["newFinalGrades"] = 250*(5*15+5)*10
    result["separateDirectGrades"] = 250*5*10
    result["roundsSha256"] = sha(out/"rounds.jsonl")
    save(out/"summary.json",result)
    with (out/"결과.txt").open("x",encoding="utf-8") as f:
        f.write("1001~1250회 · 회차별 최종 10게임 · 이미 여러 번 분석한 과거 구간\n")
        def write_group(title, seq, names):
            f.write("\n"+title+"\n")
            for n,label in names.items():
                s=seq[n]
                f.write(f"{label} | 1·2·3·4·5등 게임 {s['counts']} | 3등 이상 {s['highRounds']}회 | 4등 이상 {s['fourthRounds']}회 | 당첨 {s['anyRounds']}회 | 10게임이 쓴 서로 다른 번호 평균 {s['meanBalls']:.1f}개\n")
                if s["rawHighRounds"] is not None:
                    f.write(f"  원본 3등 이상 {s['rawHighRounds']}회 · 원본 5등 400개 이상 {s['rawFifth400']}회 · 200개 미만 {s['rawFifthBelow200']}회\n")
                for hit in s["top"]:
                    f.write(f"  {hit['draw']}회 {hit['slot']}번째 {hit['numbers']} {hit['grade']}등\n")
        write_group("기존 원본 3.00배 · 선별 방식 15종과 대조 방식",result["original"][primary],{**family,**controls})
        write_group("원본 생성 방식 5종 · 같은 토너먼트",result["sources"],upstream)
        write_group("원본 생성 방식 5종 · 같은 원본에서 무작위 10게임 대조",result["sourceRandom"],upstream)
        write_group("원본에 맞추기 전 직접 설계한 10게임",result["unmapped"],direct)
        for w in weights:
            if w!=primary: write_group("기존 원본 "+w+"배",result["original"][w],{**family,**controls})
        f.write("\n주 비교 20개 방식을 고정하고 당첨번호만 균등 추첨으로 바꾼 1,024회 모의실험\n")
        for key,label in (("maximumHitRounds","한 방식의 최다 3등 이상 회차"),("armsWithHit","3등 이상이 한 번이라도 나온 방식 수"),("sumOfHitRounds","방식별 3등 이상 회차 수의 합")):
            s=result["fairBenchmark"][key]
            f.write(f"{label} | 실제 {s['observed']} · 모의평균 {s['simMean']:.2f} · 모의 중앙 95% 범위 {s['simCentral95']}\n")


def run(out,tmp):
    prior_plan,prior_summary=read(REF/"plan.json"),read(REF/"summary.json")
    assert sha(REF/"source.zip")==prior_plan["fixedSourceZipSha256"] and sha(REF/"rounds.jsonl")==prior_summary["roundsSha256"]
    assert sha(raw/"rounds.jsonl")==prior_plan["rawRowsSha256"] and sha(raw/"prizes.json")==prior_plan["rawPrizesSha256"]
    assert sha(engine["SOURCE"])==prior_plan["inputSha256"]
    refs,baselines,prizes=read_rows(raw/"rounds.jsonl"),read_rows(REF/"rounds.jsonl"),read(raw/"prizes.json")["byRound"]
    assert len(refs)==len(baselines)==len(prizes)==250
    build(out,tmp)
    save(out/"plan.json",{"scope":"retrospective design; 1001..1250 previously inspected and excluded from independent final",
         "draws":[1001,1250],"history":"only latest 156 main results through T-1 for methods; ordered original generator and focus archived",
         "families":[direct,slates,nets,upstream],"primary":"15 shared-pool selectors at 3.00 and five new sources plus frozen tournament; one count per case per target draw with any grade <=3",
         "controls":"same-weight native/representative/tournament/random; paired primary comparison against original 3.00 tournament; 20 McNemar tests with Bonferroni; 4 other weights descriptive",
         "sourceFactor":"five unique 12000-ticket sources independent of legacy weights; recompute all grades and compare random ten on each",
         "diagnostics":"direct targets graded once per draw; mapped to raw by joint assignment; structural old-union exact overlap and game-pair overlap; old-union for sources/direct uses old primary weight",
         "null":"1024 simulations on frozen primary sets; all methods share same artificial draw per round and replication; range diagnostic, not out-of-sample validation",
         "primaryWeights":list(weights),"archivedSeeds":prior_plan["rawSeed"],"newSeeds":"0x1bcb86f52a9057 + draw*1000003; distinct source, slate and network salts",
         "runtime":platform.platform(),"inputSha256":prior_plan["inputSha256"],"rawRowsSha256":prior_plan["rawRowsSha256"],
         "priorRowsSha256":prior_summary["roundsSha256"],"priorSourceZipSha256":prior_plan["fixedSourceZipSha256"],
         "currentSourceZipSha256":sha(out/"source.zip"),"exeSha256":sha(tmp/"choose"),"nullExeSha256":sha(tmp/"null")})
    draws = engine["load_draws"]()
    rows,old_balls,old_within = [],defaultdict(list),0
    with ExitStack() as stack:
        proc = original["bridge"]["start"](stack,[tmp/"choose"])
        log=stack.enter_context((out/"rounds.jsonl").open("x"))
        for ref,baseline,prize in zip(refs,baselines,prizes,strict=True):
            draw=ref["draw"]
            assert draw==1001+len(rows)==baseline["draw"]==prize["draw"]
            assert baseline["historyThrough"]==ref["historyThrough"]==draw-1 and ref["poolSeed"]==0x145B2+draw*1000003
            history=[mask(b[:6]) for b in draws[draw-157:draw-1]]
            assert len(history)==156
            origins={w:read_origin(proc,draw,history,ref,baseline,w) for w in weights}
            sources=read_sources(proc,draw,history)
            actual=draws[draw-1]
            assert actual==prize["winningMain"]+[prize["bonus"]]
            row={"draw":draw,"historyThrough":draw-1,"original":{},"sources":{},"sourceRandom":{},"unmapped":{},"sourceHashes":{}}
            for w,(pool,before,selected) in origins.items():
                raw_counts=engine["grade"](pool,actual)
                assert raw_counts==prize["cases"][w]["counts"] and before==origins[primary][1]
                old_batches=[baseline["cases"][w][n]["games"] for n in old["NAMES"]]
                old_union=set().union(*old_batches)
                if w==primary:
                    ref_union=old_union
                    for n,g in zip(old["NAMES"],old_batches,strict=True):
                        old_balls[n].append(structure(g,old_union)["balls"])
                    old_within+=sum(len(set(a)&set(b)) for a,b in combinations(old_batches,2))/190
                winning={(hit["grade"],tuple(hit["numbers"])) for hit in prize["cases"][w]["topThreeTickets"]}
                row["original"][w]={}
                for n,g in selected.items():
                    rec=record(g,draw,actual,raw_counts,old_union)
                    for m,rank in zip(g,rec["grades"],strict=True):
                        if 0<rank<=3: assert (rank,tuple(old["prev"]["numbers"](m))) in winning
                    if n in controls: assert rec["grades"]==baseline["cases"][w][n]["grades"]
                    row["original"][w][n]=rec
            for n,g in origins[primary][1].items():
                row["unmapped"][n]=record(g,draw,actual,None,ref_union)
            for n,(p,g,rnd) in sources.items():
                raw_counts=engine["grade"](p,actual)
                row["sourceHashes"][n]=hashlib.sha256(b"".join(m.to_bytes(6,"little") for m in p)).hexdigest()
                row["sources"][n]=record(g,draw,actual,raw_counts,ref_union)
                row["sourceRandom"][n]=record(rnd,draw,actual,raw_counts,ref_union)
            log.write(json.dumps(row,separators=(",",":"))+"\n")
            log.flush()
            os.fsync(log.fileno())
            rows.append(row)
            if len(rows)%50==0: print(f"{len(rows)}/250",flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    assert len(rows)==250 and rows[-1]["draw"]==1250
    finish(out,tmp,rows,old_balls,old_within)


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-diverse-") as tmp:
            run(out,Path(tmp))
    except BaseException:
        save(out/"failure.json",{"status":"incomplete","exception":traceback.format_exc()})
        raise
