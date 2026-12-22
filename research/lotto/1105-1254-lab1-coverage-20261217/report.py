from view import page
from panels import *
root=Path("결과")
result=read(root/'summary.json')
profiles=result['profiles'];stats=result['details'];pre=read('locked.json')
seeds=result['p'];last=result['seq'][-1];picks=result['rank'];detail=stats['최근150']['rows']
def short(k):return '기존 실험실 1' if k=='기존' else k
def get(k,label='최근150'):return stats[label]['rows'][k]
def percent(x,n=2):return f'{x:.{n}f}%'
def pp(x,n=2):return f'{x:+.{n}f}%p'
def unique(z):return list(dict.fromkeys(z))
def fmt_ci(a):return f'{a[1]:+.2f}~{a[2]:+.2f}%p'
def tag(d):return '충족' if d else '미충족'
def summary_report():
    top,stable=pre['top'],pre['stable']
    best,area=result['bestSolo'],result['bestJointArea']
    improvers=[k for k in picks if profiles[k]['improveBoth']]
    theory=[i for i,v in profiles.items() if i!='기존' and v['fairNeverLower']==seeds and v['fairGainFinal']>1e-7]
    both=[i for i in theory if profiles[i]['qualified']]
    first=picks[0] if picks else best
    page(root,first)
    selection=unique(['기존',top,stable,*picks[:3],best,area,'K-best','G-grow','G-fit','K-fit','U-R'])
    labels=['최근50','최근100','최근150']
    earlier=['첫50','중간50','최근50']
    text=[]
    w=text.append
    w('# 실험실 1 교체 후보와 세 방식의 합산 적중')
    w('')
    w('[후보별 비교 화면](실험실1-비교.html) · [전체 표](전체비교.csv) · [단독 적중 회차](단독적중회차.csv) · [상승 조건](상승조건.csv)')
    w('')
    w('2026년 12월 17일 · 1105~1254회 · '+str(seeds)+'개 공통 시드 · 한 방식당 '+f'{seeds*150:,}묶음, {seeds*1500:,}게임. 실제 추첨은 150회다.')
    w('')
    w('## 먼저 볼 결과')
    w('')
    w(f"- **관측된 상승 조건**을 통과한 주 후보는 67개 중 {len(picks)}개다. "+(('순서는 '+', '.join(picks)+'이다.') if picks else '통과자가 없으므로 실험 기록상 1위를 조건 통과로 간주하지 않는다.'))
    w(f"- 시드를 앞뒤로 나누었을 때도 양쪽에서 기존보다 단독 적중이 늘어난 통과 후보는 {len(improvers)}개다.")
    w(f"- **10게임의 당첨 범위가 어느 시드에서도 이전 회차보다 줄지 않고 증가한 적이 있는 방식**은 {', '.join(theory) or '없음'}. 이 중 관측 상승 조건도 충족한 방식은 {', '.join(both) or '없음'}.")
    w(f"- **세 방식의 과거 합산 적중률**은 {best}가 {percent(get(best)['combined'])}로 가장 높았다. 고정 20장이 모두 빗나간 경우에 기존보다 {get(best)['inc']:+,}묶음 더 적중했다. 같은 기준으로 공정 추첨에서 합산 당첨 범위가 가장 넓은 방식은 {area}({percent(get(area)['area'],4)})였다. 둘 다 모든 결과를 본 뒤 확인한 최고값이다.")
    w('')
    w('## 최근 기간과 단독 적중')
    w('')
    w('한 회차·시드의 10게임 중 적어도 한 게임이 본번호 3개 이상을 맞히면 한 번 적중한 것으로 센다. 균형형과 실험실 2의 첫 10게임씩 총 20게임이 모두 빗나갔을 때 실험실 1만 맞힌 것이 단독 적중이다. 시드당 회차 수는 단독 적중 묶음 수를 공통 시드 수로 나눈 평균이다.')
    for lab in labels:
        info=stats[lab];n=info['n'];miss=info['miss']
        w('')
        w('### '+lab.replace('최근','최근 ')+'회')
        w('')
        w(f"총 {n:,}묶음 중 두 고정 방식이 함께 실패한 경우는 {miss:,}묶음이다. 이 두 방식만 합친 적중률은 {percent(100*(n-miss)/n)}다.")
        w('')
        w('| 실험실 1 | 자체 적중률 | 단독 적중 | 시드당 단독 회차 | 두 방식 실패 시 적중률 | 합산 적중률 | 합산 차이 |')
        w('|---|---:|---:|---:|---:|---:|---:|')
        for k in selection:
            r=get(k,lab)
            w(f"| {short(k)} | {r['pct']:.2f}% | {r['solo']:,} | {r['eq']:.2f} | {r['conditional']:.2f}% | {r['combined']:.2f}% | {pp(r['pp'])} |")
    w('')
    w('## 최근일수록 좋아졌는가')
    w('')
    w('최근 50·100·150회는 서로 겹친다. 그래서 상승 판정에는 아래처럼 겹치지 않는 50회씩을 썼다. 실험실 1 자체 적중률과 기존 대비 격차가 모두 두 번 연속 증가하고 마지막 구간에서 기존 자체 적중률을 넘으며, 최근 50회와 150회에 단독 적중 수도 기존보다 많아야 한다.')
    w('')
    w('| 방식 | 1105~1154회 | 1155~1204회 | 1205~1254회 | 기존 대비 자체 차이 순서 (%p) | 관측 조건 |')
    w('|---|---:|---:|---:|---|---|')
    for k in selection:
        rr=profiles[k]
        gap=' → '.join(f'{v:+.2f}' for v in rr['relative'])
        w(f"| {short(k)} | "+' | '.join(percent(v) for v in rr['hit'])+f" | {gap} | "+('기준' if k=='기존' else tag(rr['qualified']))+' |')
    w('')
    w('## 10게임 자체와 30게임 합산의 수학적 당첨 범위')
    w('')
    w('공정한 추첨에서 본번호 8,145,060개 중 어느 한 장이라도 5등 이상을 맞히는 결과 수를 세었다. 10게임 안에서 두 장의 공통 번호가 1개 이하인 경우는 포함배제법을 썼다. 나머지는 두 번호를 고정하고 세 번째로 선택하면 당첨이 되는 번호를 배제해 모든 미당첨 조합의 수를 정확히 계산했다. 첫 설계 표본에서는 직접 전수 열거와 대조했다. 아래 각 열은 해당 회차와 시드별 당첨 범위의 평균이다.')
    w('')
    w('| 방식 | 자체 초기 50회 | 자체 중간 50회 | 자체 최근 50회 | 합산 150회 | 합산 차이 |')
    w('|---|---:|---:|---:|---:|---:|')
    for k in selection:
        v=get(k)
        w(f"| {short(k)} | "+' | '.join(percent(x,5) for x in profiles[k]['area'])+f" | {v['area']:.5f}% | {pp(v['coverdiff'],4)} |")
    g=result['growth'];a=result['warm']
    w('')
    w(f"G-grow와 G-fit의 자체 범위는 1105회 평균 {g['start']:.6f}%에서 1254회 평균 {g['end']:.6f}%로 변했다. 149번의 회차 전환 중 범위가 커진 횟수는 시드당 평균 {g['steps']:.2f}회, 같은 범위를 유지한 횟수는 {g['flat']:.2f}회다. 첫 회차보다 평균 {pp(g['end']-g['start'],6)} 개선됐다. 앞선 설계 표본 16개 시드의 최고 배치도 사용할 수 있게 하면 시드당 {a['steps']:.2f}회만 더 개선됐다. 이 추가 계산은 이전 구조를 보유한 경우의 범위만 비교한 것으로 당첨 결과를 다시 만들지 않았다.")
    w('')
    w('고정 20장이 매회 달라지므로 실험실 1의 자체 범위를 유지해도 합산 범위가 유지된다는 보장은 없다. 유효한 서로 다른 10게임의 1등 당첨 범위는 모두 10/8,145,060으로 같다.')
    w('')
    w('## 특정 회차와 시드의 영향')
    w('')
    w('시드별로 150회에서 센 단독 적중 차이를 앞뒤 시드군별로 더했다. 별도로 각 회차에서 시드를 먼저 평균한 뒤 기존 대비 합산 차이가 가장 큰 8회를 빼고 남은 142회의 차이를 구했다. 이 제외 분석은 민감도 점검으로 원래 150회 결과를 대체하지 않는다.')
    w('')
    w('| 방식 | 앞 시드군 순증 | 뒤 시드군 순증 | 우세·동률·열세 회차 | 8회 제외 합산 차이 | 95% 구간 | 69개 보정 구간 |')
    w('|---|---:|---:|---:|---:|---:|---:|')
    for k in selection[1:]:
        v=profiles[k];c=v['realSolo']
        w(f"| {k} | {v['halfSolo'][0]:+,} | {v['halfSolo'][1]:+,} | {v['wins']}·{v['ties']}·{v['loss']} | {pp(v['top8'])} | {fmt_ci(c)} | {c[3]:+.2f}~{c[4]:+.2f}%p |")
    w('')
    w('구간은 시드 평균을 낸 짝지은 150개 회차 차이의 근사 t 구간이다. 마지막 열은 같은 지표를 본 69개 후보에 대한 Bonferroni 보정이다. 여러 기간과 기존 연구에서 반복된 선택까지 모두 보정한 것은 아니다. 별도 불확실성 표에서는 본 실험 67개를 대상으로 10·25회 블록을 다시 뽑아 확인한 구간을 제공한다.')
    w('')
    w('## 최종 10게임 등수별 개수')
    w('')
    w('| 방식 | 5등 | 4등 | 3등 | 2등 | 1등 |')
    w('|---|---:|---:|---:|---:|---:|')
    for k in ['균형형','실험실2']+selection:
        w('| '+short(k)+' | '+' | '.join(f'{x:,}' for x in get(k)['grade'])+' |')
    w('')
    w('## 설계와 자료')
    w('')
    w(f"- 955~1104회에 16개 시드를 적용해 단독 적중 1위 {top}와 구간별 단독 개선 최솟값 1위 {stable}를 먼저 고정했다. 그 뒤 평가한 1105~1254회는 다른 과거 연구에서도 사용해 독립적인 신규 검증 구간이 아니다. 본 실험 67개에 보조 실험 G-fit과 K-fit을 더했다.")
    w(f"- 비교에 사용한 패널은 2101~{last}이며 같은 시드·회차의 고정 20장을 공유했다. 기준의 원본·선발은 앱 Kotlin을 이용했고 실제 저장된 추천과 숨김 목록은 사용하지 않았다. 고정 20장 간 완전 중복은 제외했다. 기존 방식은 실험실 1 원본 10 + 95998, 균형형은 G6 + I09-03, 실험실 2는 R5-F52-6A다. 균형형 1255회 설정을 과거 회차로 소급했다.")
    w('- 1~1253회 기존 연구 데이터에 [1254회 결과](https://www.yna.co.kr/view/AKR20261212046900002)를 더했다. 해당 회차의 당첨번호는 채점에만 사용했다. 앱 설정 및 휴대폰은 변경하지 않았다.')
    w('')
    w('[사전 설계](../design.md) · [방식별 설명](../methods.md) · [보조 실험](../structure.md) · [설계 성적](../설계구간.csv) · [사전 후보](../locked.json) · [회차별 평균](회차별집계.csv) · [누적 배치](누적배치.csv) · [원본 진단](원본진단.csv) · [주 실험 불확실성](회차별불확실성.csv)')
    with (root/'결과.md').open('x') as f:f.write('\n'.join(text)+'\n')
if __name__=='__main__':summary_report()
