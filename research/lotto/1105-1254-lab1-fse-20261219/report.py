from performance import *
def build():
    lock=locked();pick=lock['winner'];models=lock['labels']
    base=read('cache/eval0.json')['details']
    data=read(out/'통합.json')
    extra=read(out/'독립검산.json')
    structure=read(out/'구조.json')
    info=base['기본']
    result=[]
    def add(t):result.append(t.strip())
    def table(header,rows):
        start=header.split()
        val=[start,['---']+['---:']*(len(start)-1)]+list(rows)
        for row in val:assert len(row)==len(start),row
        add('\n'.join('| '+' | '.join(map(str,row))+' |' for row in val))
    short=dict(zip(refs,['기존','F','S','E']))
    def key(name):return short.get(name,name)
    def pc(x):return f'{x:.2f}%'
    def plus(x):return f'{x:+d}'
    def ok(x,p):
        return all(info[x][p]['against'][f]['robust'] for f in refs)
    def same(x,p,group):
        rows=[z for z in data['diffs'] if z[0] in group and z[2]==p and z[3]==x]
        assert len(rows)==len(group)*4
        return [int(all(z[-1] for z in rows if z[0]==g)) for g in group]
    def measures(q,period,names):
        for name in names:
            v=q[name][period]
            yield [key(name),pc(v['own']),*v['totals'][:3],*v['grade'],v['longest'],v['triple']]
    def avg(k,period,group):
        a=[v[5:15] for v in data['rows'] if v[0] in group and v[2]==period and v[3]==k]
        assert len(a)==len(group)
        return np.mean(a,axis=0)
    def overview(period,group):
        for name in refs+models:
            v=avg(name,period,group)
            yield [key(name),pc(v[0]),*[f'{x:.2f}' for x in [*v[1:4],*v[5:10]]]]
    new=trials[1:]
    headers='방식 당첨률 연속쌍 4등이상 등수상승 5등 4등 3등 2등 1등'
    add('# 실험실1의 전환 구조와 상위 등수 실험')
    add(f'**앞 100회에서 고른 대표는 {pick}이다.** {lock["designs"]:,}개 설정을 30분 단위로 네 차례에 나누어 비교했다. 1105~1204회에서 각 대표를 선발하고 기본과 네 종류의 새 원본으로 종합 후보를 정했다. 이후 1205~1254회의 결과를 열었다.')
    add('## 한 회씩 제외해도 연속 당첨과 4등 이상이 모두 늘었는가')
    add('각 원본 안에서 제외 전과 매회 하나씩 뺀 결과가 기존, F, S, E 모두보다 높을 때만 통과로 표시한다. 동률은 미통과다. 과거 원본 여섯 종류는 이번 실험의 후보 선발에 사용하지 않았다.')
    table('후보 기간 기본 새원본 기존재생성',([name,p,'통과' if ok(name,p) else '미통과',f'{sum(same(name,p,new))}/4',f'{sum(same(name,p,hold))}/6'] for name in models for p,_,_ in periods[:3]))
    add('## 비교 조건')
    add("""- 기존은 10번 원본과 95998번 압축이다. F는 F-057-013-05, S는 S_A4800, E는 E-002-079-10이다. 균형형 G6 + I09-03과 실험실2 R5-F52-6A의 20게임을 고정했다.
- 기본 원본에서만 기존 실험의 F·S·E가 고른 게임과 등수가 모두 같은지 확인했다. 원본을 바꿀 때는 같은 규칙을 새로 적용했다. 기존 10+95998은 자체 원본과 선발 방식을 유지한다. 새로운 12,000개는 공통으로 남기는 게임과 새로 만든 게임이 섞여 있다. 독립 추첨을 추가한 실험이 아니다.
- 매회 직전까지의 기록으로 10게임을 선택했다. 기본 71개 시드는 2101~2171이다. 50회 기준 3,550묶음, 100회 기준 7,100묶음, 150회 기준 10,650묶음의 합계다. 각 회차에서 71번 생성한 결과를 같은 비중으로 평균했다. 5등부터 1등까지는 게임 수다.
- 당첨률은 10게임 중 5등 이상이 한 게임이라도 나온 비율이다. 연속 쌍은 연달아 당첨된 인접 회차 수다. 3회 연속이면 2쌍이다. 4등 이상은 해당 등수가 하나 이상 나온 시드별 회차 수다. 등수 상승은 연속 당첨 중 최고 등수가 직전보다 오른 경우다. 최장은 한 시드에서 가장 길게 이어진 당첨 회차 수다. 3연속은 세 회가 모두 당첨된 구간 수로 겹치는 구간도 센다.
- 한 회를 뺄 때는 모든 시드에서 해당 회차와 인접한 연결을 집계에서 뺀다. 양쪽을 새로 잇지 않는다. 실제 추첨 이력과 이후 선택 경로는 유지한다. 기초 생성기에 입력하는 이력 자체를 편집하는 실험은 아니다.
- 기간 50·100·150회는 서로 겹친다. 이력 150회는 앞선 실험에서 사용됐다. 별도 미래 구간에서 검증되지 않았고 운영 설정을 변경하지 않았다.""")
    add('## 실험별 진행 기록')
    rows=[]
    for j in range(1,5):
        d,r=chosen(j)
        rows.append([30*j,r['id'],f"{r['count']:,}",f"{r['unique']:,}",r['full'],r['pass2'],r['pass4']])
    table('분 대표 설정수 구분된경로 제외전통과 한회제외통과 네조건통과',rows)
    add('각 시점의 기본과 해당 새 원본에서 모두 통과한 설정 수다. 네 조건 통과는 연속 쌍과 4등 이상 모두 증가하고 등수 상승과 당첨 회차도 감소하지 않은 경우다. 경로 수는 해당 구간 안에서 추적한 선택 조합 기준이다.')
    for j in range(1,5):
        d,r=chosen(j)
        add(f"""**{30*j}분 · {d['name']}**  
{d['goal']}  
[선발 비교표](part{j}/비교.csv) · [직전 결과별 성적](part{j}/상태별.csv) · [조건](part{j}/조건.json)""")
    add('[사전 계획](계획.md) · [최종 선발 순서](결과/선발순서.csv) · [선발 구간 원본별 평가](결과/선발교차.csv)')
    add('## 기본 원본 성적')
    for p,a,t in periods[:3]:
        add(f'### {p}회 · {a+1105}~{t+1104}회')
        table(headers+' 최장 3연속',measures(info,p,refs+models+['독립균등']))
    add('### 겹치지 않는 50회 구간')
    table('방식 구간 당첨률 연속쌍 4등이상 등수상승',([key(name),f'{1105+a}~{1104+t}',pc(info[name][p]['own']),*info[name][p]['totals'][:3]] for name in refs+models for p,a,t in [periods[4],periods[5],periods[0]]))
    add('### 선발 후보에서 기준을 뺀 차이')
    rows=[]
    for p,a,t in periods[:3]:
        for q in refs:
            x=info[pick][p]['against'][q]
            rows.append([p,key(q),*map(plus,x['delta'][:3]),*map(plus,x['low'][:3]),f"{x['both']}/{t-a}",f"{x['two'][1]}/{x['two'][0]}"])
    table('기간 기준 연속차 상위차 상승차 최저연속차 최저상위차 최저상승차 한회제외우세 두회제외우세',rows)
    add('상위는 4등 이상이다. 최저 차이는 한 회씩 제외할 때 지표별로 가장 불리한 차이다. 두 회를 동시에 제외한 경우는 추가 점검이다.')
    for group,title in [(new,'이번에 만든 새 원본 4종'),(hold,'앞선 실험의 재생성 원본 6종')]:
        add('## '+title)
        add('아래는 71개 시드의 합계를 각 원본에서 계산한 뒤 원본 간 평균을 낸 값이다. 한 회를 제외하기 전 수치다.')
        for p,a,t in periods[:3]:
            add('### '+p+'회')
            table(headers,overview(p,group))
        rows=[]
        for p,a,t in periods[:3]:
            for q in refs:
                z=[v for v in data['diffs'] if v[0] in group and v[2:5]==[p,pick,q]]
                assert len(z)==len(group)
                rows.append([p,key(q),sum(v[-2] for v in z),sum(v[-1] for v in z),min(v[9] for v in z),min(v[10] for v in z)])
        table('기간 기준 선발후보우세원본수 한회제외후우세원본수 최저연속차 최저상위차',rows)
    add('## 추가 시드 3001~3010')
    for p,a,t in periods[:3]:
        add('### '+p+'회')
        table(headers+' 최장 3연속',measures(base['추가'],p,refs+models))
    add('## 최근 50회에서 선발 후보와 기준의 차이')
    def bounds(a,b):return '계산 불가' if a is None else f'{a:+.3f} ~ {b:+.3f}'
    table('기준 지표 차이 95%구간 보정구간',([key(q),m if j!=3 else '당첨률(%p)',f'{v[0]:+.3f}',bounds(*v[1:3]),bounds(*v[3:5])] for q in refs for j,(m,v) in enumerate(zip(metric,info[pick]['최근50']['against'][q]['ci']))))
    add('당첨률 외의 차이 단위는 한 시드당 횟수다. 동일 회차에서 시드 차이를 평균하고 인접 4회까지의 자기상관을 반영한 근사 구간을 계산했다. 모든 설정 수에 4개 기준·4개 지표·3개 기간을 곱해 Bonferroni 보정했다. 과거에 반복한 탐색 전체를 보정하지 못했고 상위 등수는 드물어 불확실성이 크다.')
    add('## 추첨 전 조합에서 계산한 확률')
    table('방식 앞100자체 앞100합산 뒤50자체 뒤50합산 전체자체 전체합산',([key(row[0]),*[f'{v:.4f}%' for v in row[1:]]] for row in structure['raw']))
    add('본번호 조합 8,145,060개가 동일한 확률일 때 10게임 또는 세 방식의 30게임 중 하나 이상이 5등 이상인 비율을 전수 계산해 평균했다. 네 기준은 이전에 같은 조합으로 계산한 값을 사용했다. F·S·E와 새 후보에서는 10게임 안의 각 두 게임이 번호를 한 개 이하 공유한다. 따라서 두 게임에서 동시에 네 개 이상을 맞힐 수 없다. 이들 모두 4등 이상은 113,500/8,145,060으로 약 1.39348%다. 서로 다른 10게임의 1등 확률은 10/8,145,060으로 같다.')
    add('## 검산 자료')
    add(f"""기본 원본의 총 {extra['games']:,}게임을 본번호와 보너스 번호로 다시 판정했다. 시드·기간·기준별 한 회 제외 비교 {extra['checks']:,}건도 별도로 계산했다. 이전 여섯 원본의 기준 성적 {data['checked']}행을 기존 기록과 대조했다. 모든 결과는 과거 탐색이며 앱 빌드·전체 테스트·설치·기기 데이터 변경·커밋은 수행하지 않았다.

[기본 집계](결과/기본성적.csv) · [재생성 원본별 집계](결과/재생성성적.csv) · [회차별 제외](결과/회차별제외.csv) · [제외 비교](결과/제외비교.csv) · [시드별 최고 등수](결과/시드별최고등수.csv) · [추가 시드](결과/추가시드.csv) · [구간 추정](결과/구간추정.csv)""")
    return '\n\n'.join(result)+'\n'
if __name__=='__main__':
    text=build()
    with open('종합결과.md','x') as f:f.write(text)
    print('report',len(text),stamp())
