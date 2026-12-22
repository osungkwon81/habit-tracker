"""Rolling comparison of twenty final-ten selectors on identical archived raw pools."""
import json
import os
import runpy
import subprocess
import tempfile
import traceback
import zipfile
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
TEN = ROOT.parent / "1001-1250-ten-compressions-20261201"
REF = TEN / "run-20261201T132350Z-d2537af4"
prev = runpy.run_path(str(TEN/"replay.py"))
base, original, raw, engine = (prev[k] for k in ("base","original","raw","engine"))
sha, save, read, read_rows = (prev[k] for k in ("sha","save","read","read_rows"))
mask, numbers, has_prize = (prev[k] for k in ("mask","numbers","has_prize"))
WEIGHTS, PRIMARY = prev["weights"], "3.00"
NAMES = {
    "localLevel":"번호별 출현 추세 연장", "cycle":"번호별 반복 주기", "surprise":"출현 급증·급감 반반",
    "lagLogit":"최근 출현을 이용한 로지스틱 회귀", "tripletLift":"기대보다 자주 나온 세 번호",
    "medoids":"원본 10개 군집의 대표", "sliced":"여덟 투영축의 분위 구간 분산",
    "splitPairs":"번호 절반을 공유하는 짝 구성", "independentSets":"희귀 세 번호를 겹침 없이 배치",
    "boundary":"조합 밀도의 중심과 양끝 분산", "lastDigit":"끝자리 분포 재현",
    "residue":"3·5로 나눈 나머지 패턴", "rankQuantile":"정렬 위치별 백분위 대표",
    "repeatState":"직전 회차와 겹치는 번호 수 예측", "sumDynamics":"비슷한 회차 다음의 합계·범위",
    "bootstrap":"과거 26회 묶음 재표집", "tree":"동반 출현 연결망의 중심별 선택",
    "orderedChain":"정렬한 번호 사이의 조건부 출현", "tournament":"39회씩 네 단계 토너먼트",
    "inverse":"원본에서 드문 번호에 역가중 추출"}
CONTROLS = {"native":"기존 앱", "representatives":"이전 대표 조합", "analogue":"이전 과거 회차 포괄",
            "determinant":"직전 번호 구성 분산", "random":"원본 무작위"}
ALL = {**NAMES, **CONTROLS}


def count_outcomes(grades):
    exact = Counter(g for batch in grades for g in batch)
    return {"exact1To5": [exact[g] for g in range(1,6)],
            "hitRounds3plus": sum(has_prize(b,3) for b in grades),
            "hitRounds4plus": sum(has_prize(b,4) for b in grades),
            "anyPrizeRounds": sum(has_prize(b,5) for b in grades)}


def summarize(rows, w):
    answer = {}
    raw_hits = sum(r["raw3plus"][w] > 0 for r in rows)
    for name in ALL:
        batches = [r["cases"][w][name] for r in rows]
        grades = [b["grades"] for b in batches]
        stats = count_outcomes(grades)
        eligible = [has_prize(b,3) for b in grades]
        stats.update({"rawHitRounds": raw_hits, "conditionalRate": sum(eligible)/raw_hits,
                      "hitRoundRateWilson95": base["wilson"](sum(eligible),len(rows)),
                      "conditionalWilson95": base["wilson"](sum(eligible),raw_hits),
                      "first125": count_outcomes(grades[:125]), "last125": count_outcomes(grades[125:]),
                      "topGames":[{"draw":r["draw"], "slot":slot, "numbers":numbers(game), "grade":g}
                                  for r,b in zip(rows,batches,strict=True)
                                  for slot,(game,g) in enumerate(zip(b["games"],b["grades"],strict=True),1)
                                  if 0 < g <= 3]})
        if name in NAMES and w == PRIMARY:
            stats["paired"] = {}
            for c in CONTROLS:
                test = base["paired_stats"](eligible, [has_prize(r["cases"][w][c]["grades"],3) for r in rows])
                del test["bonferroni15"]
                test["adjustedFor100"] = min(1.,len(NAMES)*len(CONTROLS)*test["exactTwoSidedMcNemar"])
                stats["paired"][c] = test
        answer[name] = stats
    return answer


def collect(out, exe, refs, baselines, prizes):
    draws = engine["load_draws"]()
    rows = []
    with ExitStack() as stack:
        proc = original["bridge"]["start"](stack, [exe])
        log = stack.enter_context((out/"rounds.jsonl").open("x"))
        for ref, prevrow, prize in zip(refs,baselines,prizes,strict=True):
            draw = ref["draw"]
            assert draw == 1001+len(rows) == prevrow["draw"] == prize["draw"]
            assert ref["historyThrough"] == prevrow["historyThrough"] == draw-1
            assert ref["poolSeed"] == 0x145B2 + draw*1000003
            history = [mask(b[:6]) for b in draws[draw-157:draw-1]]
            assert len(history) == 156
            labels = original["trial"]["prior"]["trend"]["label_order"]([n-1 for n in ref["top15"]])
            pools, choices = {}, {}
            for w in WEIGHTS:
                pool = original["ordered_pool"](w,ref["poolSeed"],labels)
                tickets = list(pool)
                assert len(tickets) == 12000
                wid = int(w.replace(".",""))
                original["bridge"]["send"](proc, f"{draw} {wid}\n"+" ".join(map(str,history))+"\n"+" ".join(map(str,tickets))+"\n")
                reply = list(map(int,proc.stdout.readline().split()))
                if len(reply) != 2+10*len(NAMES) or reply[:2] != [draw,wid]:
                    raise RuntimeError(f"incomplete selections for {draw}, weight {w}")
                groups = {}
                for i,name in enumerate(NAMES):
                    seats = reply[2+i*10:12+i*10]
                    assert len(set(seats)) == 10 and all(0 <= s < len(pool) for s in seats)
                    groups[name] = [tickets[s] for s in seats]
                for c in CONTROLS:
                    groups[c] = prevrow["cases"][w][c]["games"]
                assert all(len(set(games)) == 10 and all(g in pool for g in games) for games in groups.values())
                pools[w], choices[w] = pool, groups
            actual = draws[draw-1]
            assert actual == prize["winningMain"] + [prize["bonus"]]
            main, bonus = mask(actual[:6]), mask(actual[6:])
            row = {"draw":draw, "historyThrough":draw-1, "raw3plus":{}, "cases":{}}
            for w,groups in choices.items():
                raw_prizes = prize["cases"][w]
                assert engine["grade"](pools[w],actual) == raw_prizes["counts"]
                row["raw3plus"][w] = sum(raw_prizes["counts"][1:4])
                top = {(hit["grade"],tuple(hit["numbers"])) for hit in raw_prizes["topThreeTickets"]}
                row["cases"][w] = {}
                for name,games in groups.items():
                    grades = base["previous"]["grade"](games,main,bonus)
                    for g,game in zip(grades,games,strict=True):
                        nums = numbers(game)
                        hits = len(set(nums).intersection(actual[:6]))
                        check = (2 if actual[6] in nums else 3) if hits == 5 else {6:1,4:4,3:5}.get(hits,0)
                        assert g == check and (g == 0 or g > 3 or (g,tuple(nums)) in top)
                    if name in CONTROLS:
                        assert grades == prevrow["cases"][w][name]["grades"]
                    row["cases"][w][name] = {"games": games,"grades": grades}
            rows.append(row)
            log.write(json.dumps(row,separators=(",",":"))+"\n")
            log.flush()
            os.fsync(log.fileno())
            if len(rows)%50 == 0:
                print(f"{len(rows)}/250",flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    return rows


def run(out,tmp):
    plan,summary = read(REF/"plan.json"),read(REF/"summary.json")
    assert sha(REF/"rounds.jsonl") == summary["roundsSha256"] and summary["status"] == "complete"
    assert sha(raw/"rounds.jsonl") == plan["rawRowsSha256"] and sha(raw/"prizes.json") == plan["rawPrizesSha256"]
    assert sha(engine["SOURCE"]) == plan["inputSha256"]
    refs,baselines,prizes = read_rows(raw/"rounds.jsonl"),read_rows(REF/"rounds.jsonl"),read(raw/"prizes.json")["byRound"]
    assert len(refs) == len(baselines) == len(prizes) == 250
    exe = tmp/"choose"
    subprocess.run(["clang++","-O3","-std=c++17",ROOT/"choose.cpp","-o",exe],check=True)
    with zipfile.ZipFile(out/"source.zip","x",zipfile.ZIP_DEFLATED) as archive:
        for f in [Path(__file__), *(ROOT/n for n in ("choose.cpp","designs.hpp","signals.hpp","patterns.hpp"))]:
            archive.write(f,f.name)
    save(out/"plan.json",{"purpose":"exploration; 1001..1250 already examined, excluded from independent final",
         "rounds":[1001,1250],"history":"as-of T-1, selectors receive 156 completed main-number masks, without target",
         "primaryWeight":PRIMARY,"sensitivityWeights":[w for w in WEIGHTS if w!=PRIMARY],
         "casesInWireOrder":NAMES,"controls":CONTROLS,"fixedSourceZipSha256":sha(out/"source.zip"),
         "primary":"rounds that retain a 3rd-or-better in the final ten; keep ties",
         "secondary":"raw-conditional rate, exact grades, rounds with 4th or better, any prize",
         "chronologicalCheck":"choose one rule at 3.00 on first 125 ranked by upper-hit rounds then 4th-or-better rounds then declaration order; describe next 125 once",
         "uncertainty":"one unit per draw; Wilson 95%; exact McNemar and Bonferroni for 20 x 5 controls at primary weight; other weights descriptive",
         "inputSha256":plan["inputSha256"],"rawSeed":plan["rawSeed"],"rawRowsSha256":plan["rawRowsSha256"],
         "rawPrizesSha256":plan["rawPrizesSha256"],"archivedControlsSha256":summary["roundsSha256"],
         "priorPlanSha256":sha(REF/"plan.json"),"poolGeneratorSha256":plan["poolGenerationSourceSha256"],
         "upstreamRunnerSha256":sha(TEN/"replay.py"),"toolSha256":sha(exe),"historySettings":plan["nativeControl"]})
    rows = collect(out,exe,refs,baselines,prizes)
    assert len(rows)==250 and rows[-1]["draw"]==1250
    stats = {w:summarize(rows,w) for w in WEIGHTS}
    for w in WEIGHTS:
        for c in CONTROLS:
            old = summary["byWeight"][w][c]
            assert stats[w][c]["exact1To5"] == old["exactGrades1To5"] and stats[w][c]["rawHitRounds"] == old["rawEligibleRounds"]
    def early_ranking(name):
        first = stats[PRIMARY][name]["first125"]
        return first["hitRounds3plus"], first["hitRounds4plus"]
    leader = max(NAMES, key=early_ranking)
    expected_random = sum((Fraction(10*r["raw3plus"][PRIMARY],12000) for r in rows),Fraction())
    jackpot = rows[1176-1001]["cases"]["2.75"]
    save(out/"summary.json",{"status":"complete","draws":250,"gamesPerMethodAndWeight":2500,"newGamesGraded":250000,
         "primaryWeight":PRIMARY,"methods":NAMES,"controls":CONTROLS,"byWeight":stats,
         "earlyLeader":leader,"earlyLeaderLast125":stats[PRIMARY][leader]["last125"],
         "expectedUpperGamesFromRandom10At3":float(expected_random),
         "jackpot1176At275Best":{n:min((g for g in b["grades"] if g),default=None) for n,b in jackpot.items()},
         "roundsSha256":sha(out/"rounds.jsonl")})
    with (out/"결과.txt").open("x",encoding="utf-8") as report:
        report.write("로또 최종 10게임 압축 실험\n1001~1250회, 각 회차 직전까지의 데이터. 조건별 2,500게임. 이전에 살펴본 기간을 다시 사용한 탐색 결과.\n")
        for w in (PRIMARY, *(v for v in WEIGHTS if v!=PRIMARY)):
            report.write(f"\n가중치 {w}배 · 원본에 3등 이상이 있었던 회차 {stats[w]['random']['rawHitRounds']}회\n")
            for name,label in ALL.items():
                s = stats[w][name]
                counts = ' / '.join(map(str,s['exact1To5']))
                report.write(f"{label}  |  1·2·3·4·5등 게임 {counts}  |  3등 이상 {s['hitRounds3plus']}회  |  4등 이상 {s['hitRounds4plus']}회  |  한 게임 이상 당첨 {s['anyPrizeRounds']}회\n")
                for hit in s["topGames"]:
                    report.write(f"    {hit['draw']}회 {hit['slot']}번째 게임 {hit['numbers']}  {hit['grade']}등\n")


if __name__=="__main__":
    out=ROOT/("run-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+uuid4().hex[:8])
    out.mkdir()
    print(out,flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="lotto-twenty-") as tmp:
            run(out,Path(tmp))
    except BaseException:
        save(out/"failure.json",{"status":"incomplete","exception":traceback.format_exc()})
        raise
