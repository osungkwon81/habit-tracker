from input import *
from metrics import labels
from pathlib import Path
import csv
def create():
    t=read('tables.json')
    panels=read('panels.json')
    retail=read('retail-stats.json')
    votes=read('vote-stats.json')
    sim=read('negative-stats.json')
    def pct(method,i):return f"{sim['counts'][method][i]/sim['draws']:.2%}"
    def join(values):return ' | '.join(str(x) for x in values)
    def score(m,k):return t['stats'][m][str(k)]['all']['cum']
    def chart():
        out=[]
        for name in ['A','walk','wide','third']:
            for size in [2,4]:
                out.append('| '+join([t['names'][name],str(size)+'세트',*score(name,size)])+' |')
        return '\n'.join(out)
    with open('experiments.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['검토','방법','회차 수','세트 수','집계','7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등'])
        for k in ['2','4']:
            off=0 if k=='2' else 6
            for key,x in panels['groups'].items():
                n,l=key.split('-')
                w.writerow([1,n+'개 후보 · '+(l+'회' if l!='0' else '전체'),344,k,'평균 회차',*[z['avg'] for z in x[off:off+6]]])
            for m,label in [('legacy4','기존 간격 · 끝 4자리'),('prefer5','기존 간격 · 끝 5자리 우선'),('onlyA','A 전용 · 끝 5자리 우선')]:
                for situation,title in [('original','최초'),('one','1회 품절'),('secondRefusal','동일 위치 2회 품절'),('tenRefusals','동일 위치 10회 품절')]:
                    w.writerow([2,label+' · '+title,342,k,'평균 회차',*[round(v,6) for v in retail['result'][m][k][situation]['cum']]])
            for j,label in enumerate(['전체 1위','전체 상위 8개','세 구간 상위 8개씩','구간별 투표자 고정']):
                w.writerow([3,label,344,k,'평균 회차',*[v['avg'] for v in votes['metrics'][j][off:off+6]]])
            for j,label in enumerate(['고정 A','매회 1위','구간별 투표자 고정','균등 추출']):
                w.writerow([4,label,sim['draws'],k,'가상 추첨 횟수',*sim['counts'][j][off:off+6]])
    summary=f"""# 연금복권 A 설치 전 점검 결과

**기존 발급 조건을 그대로 유지한 채 A를 적용하는 것은 보류하는 편이 좋습니다.** 2세트씩 두 번 계산하면 344회 모두 4세트를 동시에 뽑은 것과 번호·순서가 같았습니다. 기존 앱의 묶음 검사는 두 번호가 적어도 세 자리 달라야 하므로 344회 중 94회만 두 묶음을 모두 통과합니다.

## 실제 당첨번호와 대조한 기록

1회는 초기 이력으로 쓰고 2~345회의 344회를 평가했습니다. 매회 해당 세트 중 최고 등수 한 번을 누적으로 집계했습니다. 한 세트에 1~5조가 포함돼 동반 2등은 따로 더하지 않았습니다. 보너스와 실구매 실적은 제외했습니다.

| 방식 | 범위 | 7등 이상 | 6등 이상 | 5등 이상 | 4등 이상 | 3등 이상 | 1등 |
|---|---|---:|---:|---:|---:|---:|---:|
{chart()}

고정 A는 345회까지 보고 선택했습니다. 사전 대표는 매회 256개 후보에서 여섯 자리 규칙을 각각 다시 골랐습니다. 기존 계산식을 쓴 재선정도 당첨 결과를 확인하기 전에 해당 회차의 번호를 정했습니다. 원래의 모든 후보와 과거의 선택 과정을 복제한 것은 아닙니다. 두 재선정 모두 1등 0회였습니다.

## 30분별 검토

1. 후보 64·256·512개와 참고 기간을 달리한 {panels['n']:,}개 설정에서 첫 4세트 7등 이상 평균은 {panels['total'][6]['avg']:.2f}회였습니다. 직전 끝자리 제외 균등 대조는 {score('exclude',4)[0]:.2f}회였습니다. 처음 29회 이후 63회씩 끊으면 고정 A는 7등 이상이 32 → 35 → 32 → 40 → 41회였습니다. 백의 자리만 새로 고른 뒤 A의 상위 자리를 재계산한 후보는 후반 63회 5등 이상이 5회에서 2회로 줄었습니다.
2. 4~345회에 실제 앱의 묶음 간격을 유지하며 둘째 번호를 교체하면 원래 1등은 10회 중 8회가 남았습니다. A 전용 실험에서는 간격 검사만 제외하고 4세트 순서를 보존했습니다. 품절 시 해당 위치만 바꾸면서 끝 5자리를 먼저 유지하고 소진되면 끝 4자리를 유지했습니다. 1세트가 동일한 빈도로 품절된다는 가정에서 기존 1등이 남은 횟수는 평균 7.5회였습니다. 실제 품절 이력은 사용하지 않았습니다.
3. {votes['total']:,}개 난수 시작값에서 투표 규칙을 63회마다 바꾸면 1위 하나를 고르는 방식보다 첫 4세트 7등 이상 평균이 {votes['metrics'][0][6]['avg']:.2f}회에서 {votes['metrics'][3][6]['avg']:.2f}회로 늘었습니다. 첫 2세트에서는 {votes['metrics'][0][0]['avg']:.2f}회에서 {votes['metrics'][3][0]['avg']:.2f}회로 줄었습니다.
4. 282회 이후를 균등한 가상 추첨 63회로 바꿔 {sim['blocks']:,}번 반복했습니다. {sim['draws']:,}회의 가상 추첨에서 첫 4세트 7등 이상은 A {pct(0,6)}, 매회 1위 {pct(1,6)}, 구간 투표 {pct(2,6)}, 무작위 {pct(3,6)}였습니다. 첫 2세트에서 A는 {pct(0,0)}였습니다. 세트별 끝자리가 모두 다르면 균등 추첨에서 기대하는 값은 각각 40%와 20%입니다.

## 권고

A의 번호 자체를 보존하려면 새 A 발급에만 최소 세 자리 차이 조건을 두지 않는 방안을 검토할 수 있습니다. 저장·구매 이력, 다른 방식의 간격 규칙, 번호 형식·중복·발급 순서 검사는 유지하는 전제입니다. A의 예측력은 확인되지 않았습니다. 실제 미래 회차에 효과가 있는지는 추첨 전에 기록한 번호로 별도 평가해야 합니다.

기존 앱의 끝 네 자리 계산, 발급 묶음 검사, 누락 위치 판정, 개별 교체 함수를 분리해 실험했습니다. 앞 두 자리는 실험 코드로 계산했습니다. 실제 앱 화면·저장소·기기 회귀 테스트, 앱 빌드·설치 및 앱 코드 변경은 하지 않았습니다.

[상세 보고서](report.html) · [등수와 구간 비교](comparison.csv) · [회차별 발급 대조](issue-check.csv) · [30분별 실험 집계](experiments.csv)
"""
    with open('summary.md','x') as f:f.write(summary)
    save('review4.json',dict(when=utc(),draws=sim['draws'],first2=pct(0,0),first4=pct(0,6),voting=pct(2,6),uniform=pct(3,6),
        conclusion='고정 A는 과거 기록의 선택 효과가 크며 균등 추첨에서 예측 우위가 확인되지 않았다. 기존 간격 조건과 발급 충돌이 있어 설치 보류를 권고한다.'))
    with open('manifest.sha256','x') as f:
        for p in sorted(Path('.').iterdir()):
            if p.is_file() and p.name!='manifest.sha256':print(sha(p),p.name,sep='  ',file=f)
    print(read('review4.json'))
if __name__=='__main__':create()
