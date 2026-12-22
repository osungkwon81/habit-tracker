from report import *
from datetime import datetime
r=obj('summary.json'); lock=obj('special-lock.json')
baseline=case(0);s=case(fixed()[2]);q,h,j=[case(lock['special'][k]) for k in ['Q','H','J']]
order=[baseline,'무작위',s,q,h,j]
group='비교+반복'
stats=r[group]
ranked=[case(i) for i in fixed()[2:]]
direct=[k for k in stats if k.startswith('직행')]
top=lambda keys,block:max(keys,key=lambda name:(r[block][name]['hits'],r[block][name]['games']))
best=top(direct,group)
next_case='직행 현행 7장'
assert [k for k in stats if all(r[t][k]['hits']>r[t][baseline]['hits'] and r[t][k]['games']>r[t][baseline]['games']
                               for t in (group,'과거 추가','새 시드'))]==[next_case]
a,b=r['과거 추가'],r['새 시드']
swap=obj('swap-summary.json')
null=obj('null-summary.json')
def w(s=''):print(s,file=out)
def intervalstr(arr):return f'{arr[0]:+.2f}~{arr[1]:+.2f}%p'
def grades(tag,names):
    w('| 방식 | 적중 묶음 | 비율 | 5등 이상 게임 | 5등 | 4등 | 3등 | 2등 | 1등 | 공정 추첨 적중 범위 |')
    w('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for name in names:
        x=r[tag][name]
        w(f"| {name} | {x['hits']:,}/{x['n']:,} | {x['pct']:.2f}% | {x['games']:,} | "+' | '.join(map(str,x['grades']))+f" | {x['exact']:.3f}% |")
    w()
with open('결과.md','x',encoding='utf-8') as out:
    w('# 실험실 2의 최종 10게임 비교')
    w()
    w('2026년 12월 15일 · 생성기와 앱 설정은 유지했다. 순위는 과거 자료를 사용한 탐색 결과이며 실제 구매 성과와 다르다.')
    w()
    w('## 주요 결과')
    w()
    w('다음 실험은 **현행 7장 유지 + 원본에서 3장 재선발**에 집중할 만하다. 실험실 2의 기존 순서에서 앞 7게임을 고정하고 원본 12,000개 전체에서 기존 게임과 당첨 범위가 덜 겹치는 3게임을 고른다. 첫 5게임은 그대로다. 이 방식은 추가 검토에 포함된 방식 중 세 비교 모두에서 현행보다 적중 묶음과 당첨 게임 수가 많았다. 차이는 작고 추가 비교 후에 확인한 패턴이므로 앱 교체 근거로 삼지 않았다.')
    w()
    w('| 비교 | 현행 적중 | 7+3 적중 | 당첨 게임 수 변화 | 묶음 비율 차이 | 보정 전 95% 구간 |')
    w('|---|---:|---:|---:|---:|---:|')
    for tag in (group,'과거 추가','새 시드'):
        old,new=r[tag][baseline],r[tag][next_case]
        delta=new['vs_app']['hit']
        w(f"| {tag} | {old['hits']:,}/{old['n']:,} ({old['pct']:.2f}%) | {new['hits']:,}/{new['n']:,} ({new['pct']:.2f}%) | {old['games']:,} → {new['games']:,} | {delta['diff']:+.2f}%p | {intervalstr(delta['unadjusted'])} |")
    w()
    w('기본 비교는 1001~1253회 40시드, 과거 추가는 313~600회 16시드, 새 시드는 1001~1253회 16시드다. 기본 비교에서 7+3은 기존에 적중하지 못한 636묶음을 새로 맞혔고 기존 적중 596묶음을 잃었다. 순증은 40묶음이다. 1등은 이 방식에서 나오지 않았다.')
    w()
    w('7+3으로 다시 고른 세 자리의 96.10%는 처음 뽑았던 160개 밖에서 들어왔다. 기본 비교 10,120묶음 중 10,116묶음에서 1~45번이 모두 한 번 이상 쓰였다. 서로 다른 번호가 많다는 사실만으로 특정 당첨번호를 예측할 수는 없다.')
    w()
    w(f"- 고정한 8개 중 1001~1253회 적중 묶음이 가장 많은 방식은 **{top(ranked,group)}**다. 현행 대비 {stats[s]['vs_app']['hit']['diff']:+.2f}%p이며 회차별 차이의 보정 전 95% 구간은 {intervalstr(stats[s]['vs_app']['hit']['unadjusted'])}다.")
    w(f"- 2,560종을 모두 보고 고른 **{q}**가 해당 구간 최고치다. {stats[q]['pct']:.2f}%였고, 앞선 313~600회에서는 {a[q]['pct']:.2f}%, 1001~1253회 추가 시드에서는 {b[q]['pct']:.2f}%였다. 별도 구간의 현행 값은 각각 {a[baseline]['pct']:.2f}%와 {b[baseline]['pct']:.2f}%다.")
    w(f"- 1001~1253회에서 1등을 한 번이라도 남긴 것 중 적중 묶음이 가장 많았던 **{h}**는 1218회 시드 11에서 1등이 있었다. 추가 과거 구간과 추가 시드의 1등은 각각 {a[h]['grades'][4]}게임, {b[h]['grades'][4]}게임이다.")
    w(f"- 전 구간 1등 사례 중 동률을 비교 구간 적중 수로 푼 **{j}**는 탐색 중 804회에서 1등이 있었다. 1001~1253회에서의 1등은 {stats[j]['grades'][4]}게임이다.")
    w()
    w('## 같은 원본 12,000개에서 단계만 바꾼 결과')
    w()
    w('1001~1253회 253회 × 40개 시드. 비율은 각 회차와 시드로 만든 10게임 중 최소 한 장이 5등 이상인 묶음의 비율이다. 여러 시드로 같은 회차를 반복했으므로 서로 다른 추첨은 253회다. 공정 추첨 적중 범위는 각 묶음이 3개 이상 맞히는 전체 본번호 결과 수를 8,145,060으로 나누어 평균했다.')
    w()
    grades(group,order+[k for k in ranked if k not in order])
    x=stats[s]
    w(f"공통 원본의 5등 이상은 평균 {x['avg']:.2f}게임이며 묶음별 표준편차는 {x['sd']:.2f}게임이다. 원본에서 1등 조합을 포함한 것은 {x['raw'][4]}묶음이었다. 160개와 48개 열은 직전 단계에서 선발된 조합만 센다.")
    w()
    w('| 방식 | 160개 5등 이상 평균 | 48개 5등 이상 평균 | 1등 잔존 수 원본 → 160 → 48 → 10 |')
    w('|---|---:|---:|---:|')
    for key in [baseline,s,q,h,j]:
        z=stats[key]
        w(f"| {key} | {z['first_mean']:.3f} | {z['mid_mean']:.3f} | "+' → '.join(str(z[k][4]) for k in ('raw','first','mid','grades'))+' |')
    w()
    w('## 추가 확인')
    w()
    w(f"313~600회는 이번 후보 선발에 쓰지 않은 과거 288회 × {a[s]['seeds']}시드다. 과거의 다른 실험에서 이미 살펴본 자료가 포함될 수 있다. 시간상 앞선 자료이므로 미래 검증으로 해석하지 않는다.")
    w()
    grades('과거 추가',order+[next_case,best])
    w(f"1001~1253회 × 새 시드 {b[s]['seeds']}개는 같은 253회에서 난수를 바꾼 결과다. 이 구간에서 차이가 반복돼도 새로운 추첨에서의 예측력을 입증하지 않는다.")
    w()
    grades('새 시드',order+[next_case,best])
    w('## 일부만 유지하고 원본에서 다시 선발')
    w()
    w('다음은 1001~1253회 40시드의 보조 실험이다. 3장 또는 7장을 먼저 고정한 다음, 혹은 한 장을 상위 3,600개나 보충 6,000개에서 무작위로 고른 다음 나머지는 12,000개 전체에서 겹침을 줄여 채웠다.')
    w()
    grades(group,[baseline,*direct])
    w('한 장 교체는 출발 조합에서 한 장만 다른 원본으로 바꿔 적중 범위를 최대화했다. 이력에 있는 정답을 이용해 번호를 교체하지 않았다.')
    w()
    w('| 시작점 | 시드 수 | 교체 전 적중 | 교체 후 적중 | 공정 범위 차이 | 실제 묶음 차이 |')
    w('|---|---:|---:|---:|---:|---:|')
    for key,x in swap[group].items():
        w(f"| {key} | {len(x['panels'])} | {x['base']['hits']:,} | {x['new']['hits']:,} | {x['fair_delta']:+.3f}%p | {x['delta']['diff']:+.3f}%p |")
    w()
    w('## 같은 목표를 두고 2,560종을 비교한 영향')
    w()
    w(f"253회의 추첨 본번호만 균등하게 다시 뽑는 가상 실험을 {null['trials']:,}회 실시했다. 매번 같은 회차의 모든 시드와 모든 방법에 공통 본번호를 적용했다. 2,560개 중 최고 적중 수가 실제 최고 {null['top']['threshold']:,}개 이상인 비율은 {null['top']['rate']*100:.2f}%였다. 최고와 현행의 차이가 실제 {null['advantage']['threshold']:,}개 이상인 비율은 {100*null['advantage']['rate']:.2f}%였다. 기존 이력에서 만든 번호들을 고정했으므로 전 과정을 재생한 유의성 검정으로 보지 않는다.")
    w()
    w(f"2,560종 × 40개 시드에 쓰인 서로 다른 최종 조합은 회차당 평균 {null['all_methods']['mean_distinct']:,.1f}개다. 고정한 모든 조합을 동시에 볼 때 253회 중 최소 한 방식이 1등을 맞힐 회차의 기댓값은 {null['all_methods']['expect']:.2f}회다. 한 번에 서로 다른 10게임만 쓰는 경우에는 각 방식의 1등 확률이 모두 10/8,145,060이다.")
    w()
    w('## 사전 고정 후보의 차이와 불확실성')
    w()
    w('1001~1253회 40시드를 회차 안에서 먼저 평균하고 253개의 짝지은 회차 차이로 t 구간을 근사했다. 조정 기준은 후보 8종 × 대조군 2종 × 지표 2종이다. 추첨 사이의 독립성을 가정하며 같은 구간을 반복 탐색한 영향까지 제거하지 않는다. 사후 선발과 별도 직행 실험에는 이 보정을 적용하지 않았다.')
    w()
    w('| 고정 후보 | 대조군 | 지표 | 차이 | 보정 전 95% | 32비교 보정 |')
    w('|---|---|---|---:|---:|---:|')
    for key in ranked:
        for ref,label in [('vs_app','현행'),('vs_random','무작위')]:
            for field,txt in [('hit','적중 묶음'),('game','당첨 게임 비율')]:
                d=stats[key][ref][field]
                w(f"| {key} | {label} | {txt} | {d['diff']:+.2f}%p | {intervalstr(d['unadjusted'])} | {intervalstr(d['adjusted'])} |")
    w()
    w('## 방법과 기록')
    w()
    for k in [baseline,s,q,h,j]:
        w(f"- {k} · "+' → '.join(desc(next(i for i in lock['ids'] if case(i)==k))))
    w()
    w('실험실 2의 Kotlin 생성·압축 코드를 JVM에서 호출했다. 저장 추천 제외 목록은 비웠다. 각 회차의 입력은 직전까지의 이력으로 제한했다. 601~900회에 4개 시드로 탐색하고 901~1000회에 다른 4개 시드로 선별했다. 이후 1001~1253회에 16개 시드와 추가 24개 시드로 고정 비교를 시행했다. 추가 시드와 과거 구간은 각각 별도로 집계했다. 앱 기준 번호의 160개, 48개, 10개 순서가 모든 묶음에서 일치해야 집계한다.')
    w()
    w('원본 1등 경로의 기본 구간은 2,560가지 선발 방식과 균등 대조군을 포함한다. 추가 구간은 사전에 확정한 13종만 대조했다. 직행과 한 장 교체는 별도 표에 집계했다. [원본 순위 및 1등 추적](원본1등-추적.csv)에서 각 사례를 확인할 수 있다.')
    w()
    w('세부 기록은 [설계](설계.md), [추가 설계](추가설계.md), [동시 비교](동시비교.md), [전체 케이스](전체-케이스.csv), [단계별 비교](단계별-비교.csv), [1등 경로](1등-경로.csv), [한 장 교체](한장교체.csv)에서 볼 수 있다.')
