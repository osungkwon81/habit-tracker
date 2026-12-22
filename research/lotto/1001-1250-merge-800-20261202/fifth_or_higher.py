"""Read the completed replay and compare average counts for prizes of every rank."""
from contextlib import ExitStack
from math import comb, sqrt
from pathlib import Path
from statistics import NormalDist, mean, median, stdev
import hashlib
import json
import sys

folder=Path(sys.argv[1]).resolve()
summary=json.loads((folder/"summary.json").read_text())
assert summary["status"]=="complete" and summary["rawCases"]==800
logs=[folder/f"seed-{r}.jsonl" for r in range(3)]
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert list(map(digest,logs))==summary["seedLogHashes"]
nseed=3
ncase=800
names=("현재 앱 방식","이전 52번","이전 242번","이전 51번","이전 248번")
days=[[] for _ in range(len(names)+ncase)]
byseed=[[[] for _ in range(nseed)] for _ in days]
higher=[[0]*nseed for _ in days]
with ExitStack() as stack:
    streams=[stack.enter_context(f.open()) for f in logs]
    for target,lines in enumerate(zip(*streams,strict=True),1001):
        row=[json.loads(line) for line in lines]
        assert all(r["draw"]==target and r["historyThrough"]==target-1 and r["rep"]==i for i,r in enumerate(row))
        for i,results in enumerate(zip(*(r["references"]+r["counts"] for r in row),strict=True)):
            for seed,grades in enumerate(results):
                higher[i][seed]+=sum(grades[1:5])
                byseed[i][seed].append(sum(grades[1:]))
            days[i].append(mean(sum(g[1:]) for g in results))
assert all(len(d)==250 for d in days)

def paired(w,c):
    delta=[a-b for a,b in zip(w,c,strict=True)]
    midpoint=mean(delta)
    error=stdev(delta)/sqrt(len(delta))
    regular=NormalDist().inv_cdf(.975)*error
    adjusted=NormalDist().inv_cdf(1-.05/(2*ncase))*error
    return dict(gamesPerDraw=midpoint,approx95=[midpoint-regular,midpoint+regular],
                approx95Bonferroni800=[midpoint-adjusted,midpoint+adjusted],
                first125=mean(delta[:125]),last125=mean(delta[125:]))

def totals(i):
    return dict(meanWin=mean(days[i]),meanWinBySeed=list(map(mean,byseed[i])),median=median(days[i]),
                meanFourthOrBetter=sum(higher[i])/(250*nseed))

references={name:totals(i) for i,name in enumerate(names)}
items=[]
for j,case in enumerate(summary["cases"]):
    i=len(names)+j
    items.append(dict(id=case["id"],pair=case["pair"],sharedPct=case["sharedPct"],
        leftExclusivePct=case["leftExclusivePct"],rightExclusivePct=case["rightExclusivePct"],
        bank=case["bank"],choice=case["choice"],first=sum(case["jackpot"]),
        kept242=case["kept242"],kept248=case["kept248"],jointBand=sum(case["jointBand"]),
        **totals(i),vsApp=paired(days[i],days[0]),vs242=paired(days[i],days[2]),vs248=paired(days[i],days[4])))

def table(k):
    return (f'{k["id"]:03d} | {k["pair"]} | 공통 {k["sharedPct"]}% | '
            f'전용 {k["leftExclusivePct"]}%·{k["rightExclusivePct"]}% | {k["bank"]} | {k["choice"]} | '
            f'5등 이상 평균 {k["meanWin"]:.3f} | 4등 이상 평균 {k["meanFourthOrBetter"]:.3f} | '
            f'1등 {k["first"]} | 1등+5등 400~500개 {k["jointBand"]} | '
            f'242번 1등 보존 {k["kept242"]} | 248번 1등 보존 {k["kept248"]}')
title=["회차당 5등 이상 게임 수",
    "중복 없는 12,000게임에서 1등부터 5등까지의 게임 수를 합산.",
    "회차마다 세 시드 평균을 먼저 구한 뒤 1001~1250회의 동일 가중 평균. 시드별 평균은 JSON에 저장.",
    "같은 회차끼리 비교한 차이의 정규 근사 구간을 JSON에 기록. 이미 살펴본 과거 결과로 미래 성과 검증과 구분.",""]
for name,x in references.items():
    title.append(f'{name} | 평균 {x["meanWin"]:.3f} | 시드별 {x["meanWinBySeed"]} | 4등 이상 평균 {x["meanFourthOrBetter"]:.3f}')
for label,predicate,key in [
    ("회차당 5등 이상 평균 최다",lambda x:True,lambda m:(m["meanWin"],m["first"])),
    ("기존 248번의 1등 7건을 모두 보존한 방식 중 평균 최다",lambda x:x["kept248"]==7,lambda m:(m["meanWin"],m["jointBand"])),
    ("기존 242번의 1등 6건을 모두 보존한 방식 중 평균 최다",lambda x:x["kept242"]==6,lambda m:(m["meanWin"],m["jointBand"])),
    ("1등이 가장 많은 방식 중 평균 최다",lambda x:x["first"]==max(m["first"] for m in items),
      lambda m:(m["meanWin"],m["jointBand"])),
    ("1등과 5등 400~500개 동시 성적이 가장 높은 방식 중 평균 최다",
      lambda x:x["jointBand"]==max(m["jointBand"] for m in items),lambda m:(m["meanWin"],m["first"]))]:
    title+=["",label,*map(table,sorted(filter(predicate,items),key=key,reverse=True)[:5])]
title+=["","전체 800개 케이스",*map(table,items)]
(folder/"5등-이상-비교.txt").write_text("\n".join(title)+"\n",encoding="utf-8")
fair=12000*sum(comb(6,k)*comb(39,6-k) for k in range(3,7))/comb(45,6)
(folder/"fifth-or-higher.json").write_text(json.dumps(dict(sourceHashes=summary["seedLogHashes"],
    analysisSha256=digest(Path(__file__)),fairDrawExpected=fair,references=references,cases=items),
    ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
