from finalscore import *
def chains():
    from itertools import groupby
    lock=decision()
    base=read(out/'기본성적.json')['details']
    with (out/'최고등수.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    text=['## 연속 당첨을 끊기지 않은 구간으로 센 결과','','연속 3회가 한 번이면 인접 쌍은 2개다. 여기서는 이 연속 기록을 하나의 구간으로 센다. 3회 이상인 구간은 2회 이상에도 포함한다. 최장은 71개 시드 중 가장 긴 기록이다.','','| 기간 | 방식 | 연속 쌍 | 2회 이상 구간 | 3회 이상 구간 | 4회 이상 구간 | 최장 |','| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for label,a,b in periods[:3]:
        for k in keys[:3]+[lock['name'],lock['labels'][-1]]:
            lengths=[len(list(g)) for row in rows if row['방식']==k and int(row['시드']) in seeds[:71] for w,g in groupby(int(row[str(i)])>0 for i in range(1105+a,1105+b)) if w]
            pairs=sum(m-1 for m in lengths)
            assert pairs==base[k][label]['totals'][0] and max(lengths)==base[k][label]['longest']
            text.append('| '+' | '.join(map(str,[label,k,pairs,*[sum(m>=j for m in lengths) for j in range(2,5)],max(lengths)]))+' |')
    return '\n'.join(text)+'\n'

def third():
    name=decision()['labels'][-1]
    chosen=decision()['name']
    base=read(out/'기본성적.json')
    resp=read(out/'재생성결과.json')
    with (out/'최고등수.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    result=['## 추가 관찰 · 3등 이상만 따로 볼 때','이 항목은 최근 50회 성적을 확인한 뒤 추가했다. 원래의 4등 이상 기준과 선발 순서는 유지했다. 표는 기본 71개 시드의 합계다.','| 방식 | 기간 | 기준 원본의 3등 이상 | 새 원본 1~6의 3등 이상 | 새 원본 평균 |','| --- | --- | ---: | --- | ---: |']
    upper={}
    for label,a,b in periods[:3]:
        for k in keys[:3]+[chosen,name]:
            data=np.array([[int(row[str(1105+i)]) for i in range(a,b)] for row in rows if row['방식']==k and int(row['시드']) in seeds[:71]])
            assert data.shape==(71,b-a)
            cnt=((data>0)&(data<=3)).sum(0)
            assert cnt.sum()==sum(base['details'][k][label]['grade'][2:])
            variants=[sum(row[11:14]) for row in resp['raw'] if row[1:4]==['기본',label,k]]
            assert len(variants)==6
            result.append(f"| {k} | {label} | {cnt.sum()} | {', '.join(map(str,variants))} | {np.mean(variants):.2f} |")
            if label=='최근150':upper[k]=cnt
    rounds=', '.join(str(i+1105) for i in np.nonzero(upper[name])[0])
    result.extend(['',f'기본 원본에서 {name}의 3등 이상 적중 회차는 {rounds}회다. 아래는 150회 중 한 회씩 제외한 결과다. 각 비교에서 해당 회차를 모든 시드에서 뺐다.','', '| 비교 기준 | 최저 연속 쌍 차이 | 최저 3등 이상 차이 | 연속과 3등 이상 모두 우세 |','| --- | ---: | ---: | ---: |'])
    for ref in keys[:3]:
        stretch=base['versus'][name]['최근150'][ref]['low'][0]
        diff=upper[name]-upper[ref]
        worst=diff.sum()-diff.max()
        assert worst>0 and stretch>0
        result.append(f'| {ref} | {stretch:+d} | {worst:+d} | 150/150 |')
    result.extend(['','같은 후보를 새 원본에 적용했을 때 150회 기준 3등 이상은 여섯 번 중 한 번만 기존과 같았고 다섯 번은 적었다. 연속 당첨도 여섯 번 모두 기존보다 적었다. 한 원본 안에서 특정 회차의 영향을 견딘 결과가 원본을 바꿔도 유지되지는 않았다.'])
    result.insert(1,'')
    result.insert(3,'')
    return '\n'.join(result)+'\n'
def report():
    lock=decision()
    chosen=lock['name'];models=lock['labels']
    full=read(out/'기본성적.json');extra=read(out/'추가성적.json')
    fresh=read(out/'재생성결과.json')
    verified=read(out/'독립집계.json')
    power=read(out/'계산확률.json')
    main=full['details'];check=full['versus'];d=main[chosen]
    labels=keys[:3]+models+keys[3:]
    display={keys[0]:'기존 10+95998',keys[1]:'W',keys[2]:'S',keys[3]:'독립 균등',keys[4]:'원본 균등'}
    def title(n):return display.get(n,n)
    parts=[]
    def add(t):parts.append(str(t).strip())
    def table0(header,rows):
        head=header.split();matrix=[head,['---']+['---:']*(len(head)-1)]
        matrix+=list(rows)
        for row in matrix:assert len(head)==len(row),row
        add('\n'.join('| '+' | '.join(map(str,row))+' |' for row in matrix))
    def pc(x):return f'{x:.2f}%'
    def pm(v):return f'{v:+d}'
    def csv0(fn):
        with (out/fn).open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
    def sc(mat,period,items):
        rows=[]
        for key in items:
            x=mat[key][period];p,t,u,c=x['totals']
            rows.append([title(key),pc(x['own']),c,p,t,u,*x['grade']])
        table0('방식 당첨률 당첨회차 연속쌍 4등이상 등수상승 5등 4등 3등 2등 1등',rows)
    passed=[k for k in models if all(check[k][w][p]['full']==b-a for w,a,b in periods[:3] for p in keys[:3])]
    late=[k for k in models if all(check[k]['최근50'][p]['full']==50 for p in keys[:3])]
    add('# 실험실1에서 W와 S를 결합한 결과')
    add(f"""**선발 후보는 {chosen}이다.** 1105~1204회의 기록을 이용해 구간별로 후보를 한 개씩 남겼고, 기본 원본과 변경한 여섯 가지 원본을 함께 보고 최종 비교 대상을 정했다. 최근 50회는 후보가 정해진 뒤 확인했다.

기본 시드에서 한 회씩 제외했을 때 연속 당첨과 4등 이상을 기존·W·S 세 기준보다 모두 늘린 후보는 최근 50회에 {len(late)}개, 50·100·150회 모두에서는 {len(passed)}개였다. 이 과거 회차들은 이전 실험에도 사용됐다. 미래 성과에 대한 독립 검증이 없어 운영 방식은 유지한다.

[방식별 전체 결과](결과/기본성적.csv) · [한 회씩 제외한 차이](결과/기본한회제외.csv) · [재생성 비교](결과/재생성성적.csv) · [시드별 최고 등수](결과/최고등수.csv)

## 실험 조건

- 2026년 12월 19일 한국 시간 오전 8시 23분 41초 시작. 반 시간마다 여섯 차례 점검했다. 총 {lock['designs']:,}개 설정을 선발 구간에서 비교했다. 모든 설정을 최근 50회에 대입해 다시 선발하지 않았다.
- 기존 실험실1은 10번 원본과 95998번 압축이다. W는 W_FW30_A4800, S는 S_A4800이다. 균형형 G6 + I09-03과 실험실2 R5-F52-6A의 20게임을 유지했다. 실험실1은 매회 10게임을 뽑는다.
- 1105~1254회에 매회 직전까지의 이력만 사용했다. 기본 시드는 2101~2171, 추가 시드는 3001~3010이다. 각 구간에서 다섯 계열의 10게임 묶음 240개와 이전 4개를 우선 포함해 원본을 12,000개로 채웠다. 비교 방식들은 같은 시드와 추첨을 사용했다.
- 각 구간에서 71개 시드의 기존 원본과 50개 시드의 새 원본으로 선발했다. 남은 21개 시드의 새 원본과 추가 10개 시드의 성적은 최종 고정 후 확인했다. 각 설정에서 뽑은 조합이 다르더라도 당첨번호는 같은 150개 회차다.
- 적중률은 회차당 실험실1의 10게임에서 한 게임 이상 5등 이상이 나온 비율이다. 4등 이상은 회차 수이며 5등부터 1등은 게임 수다. 연속 쌍은 인접한 두 회차 모두 당첨된 경우로, 3회 연속이면 2쌍이다. 등수 상승은 두 회 연속 당첨되면서 최고 등수가 오른 경우다. 경계 바깥에서 넘어온 쌍은 제외한다.
- 어떤 회차를 뺄 때는 그 회차와 양옆의 연결을 집계에서 제거한다. 앞뒤 회차를 서로 연결하지 않는다. 이후 회차의 생성 이력과 전환 상태는 원래 경로로 유지한다. 최저 차이는 지표마다 다른 회차에서 발생할 수 있다.""")
    add('## 판단에 영향을 준 결과')
    amt=check[chosen]['최근150']
    escape=check[models[-1]]['최근50']
    excluded=[r for r in csv0('기본한회제외.csv') if r['후보']==chosen and r['기간']=='최근150' and r['제외회차']=='1186' and r['기준']==keys[0]]
    second=[(x['시드'],t) for x in csv0('최고등수.csv') if x['방식']==chosen for t in map(str,range(1105,1255)) if x[t]=='2']
    assert second==[('2171','1186')] and len(excluded)==1
    add(f"""- **{chosen}**은 150회 중 어느 한 회를 빼도 W보다 연속 쌍이 최소 {amt[keys[1]]['low'][0]}개, 4등 이상이 최소 {amt[keys[1]]['low'][1]}건 더 많았다. S에 대한 최저 차이도 각각 +{amt[keys[2]]['low'][0]}개, +{amt[keys[2]]['low'][1]}건이었다. 기존 실험실1에 대해서는 150개 제외 조건 중 {amt[keys[0]]['full']}개만 두 항목을 함께 앞섰다.
- 이 후보의 2등 한 게임은 1186회에 시드 2171에서 나왔다. 선발에 사용한 기간이다. 1186회를 제외한 149회에서 기존 실험실1과 비교하면 연속 쌍은 {int(excluded[0]['연속쌍']):+d}개, 4등 이상은 {int(excluded[0]['4등이상']):+d}건이었다.
- **{models[-1]}**는 최근 50회에 어느 한 회를 빼도 기존·W·S보다 연속 쌍이 각각 최소 {escape[keys[0]]['low'][0]}개, {escape[keys[1]]['low'][0]}개, {escape[keys[2]]['low'][0]}개 더 많았다. 같은 기간 4등 이상은 {main[models[-1]]['최근50']['totals'][1]}건으로 세 기준보다 적었다. 이 결과는 다음 실험을 위한 관찰이다.""")
    add('### 서로 겹치지 않는 50회씩의 변화')
    separated=[]
    for k in keys[:3]+[chosen,models[-1]]:
        for label,span0 in [('초기50','1105~1154'),('중기50','1155~1204'),('최근50','1205~1254')]:
            x=main[k][label]
            separated.append([title(k),span0,pc(x['own']),*x['totals'][:3]])
    table0('방식 구간 당첨률 연속쌍 4등이상 등수상승',separated)
    add('선발 후보의 4등 이상 횟수와 등수 상승 횟수는 뒤 구간에서 줄었다. 연속 쌍은 구간 안에서만 세므로 세 구간을 더해도 150회 전체의 연속 쌍 수와 다를 수 있다.')
    add('## 30분별 판단')
    stages=[];rules=[]
    for i in range(1,7):
        spec,rec=selected(i)
        st=rec['first'];x=st['winner']
        stages.append([f'{i*30}분',f"{rec['k']:,}",f"{st['unique']:,}",rec['label'],x[0],x[1],x[2],rec['ws'],rec['pass2']])
        rule=rec['rule']
        rules.append(f"{i}. **{rec['name']}**  \n   {spec['goal']}  \n   [{rec['label']}의 선택 조건](part{i}/설정.json) · [해당 구간의 결과](part{i}/후보.csv)")
    table0('점검 설정수 다른경로 대표 연속쌍 4등이상 등수상승 W·S통과 세기준통과',stages)
    add('종합 비교는 위 대표 여섯 개로 제한했다. 표의 횟수는 선발에 쓴 앞 100회에 대한 기본 시드 합계다. 다른 경로는 같은 구간의 선택 게임 전체가 다른 경우다. 통과 수는 기본 원본과 당시의 새 원본 양쪽에서 전체 및 한 회씩 제외한 모든 연속 쌍과 4등 이상 비교가 엄격히 우세했던 설정 수다.')
    add('\n'.join(rules))
    add('선발 점수는 네 지표 각각의 불리한 차이를 기준으로 계산했다. 기준은 [선정 계획](selection.md)과 [여섯 대표의 고정 순서](결과/후보고정.csv)에 남겼다. 선발 구간에서 고른 대표가 뒤 50회의 모든 지표에서 최고라는 뜻은 아니다.')
    add('## 기간별 비교')
    add('횟수는 71개 시드 합계다. 회차당 시드 하나에서 10게임을 뽑으므로 최근 50회에는 3,550묶음과 35,500게임, 최근 100회에는 7,100묶음과 71,000게임, 전체 150회에는 10,650묶음과 106,500게임이다. 같은 회차의 중복 실험을 독립 추첨으로 세지 않았다.')
    for name,l,r in periods[:3]:
        add(f'### {name}회 · {1105+l}~{1104+r}회');sc(main,name,labels)
    add('### 한 시드로 본 평균과 세 방식 합산')
    items=keys[:3]+[chosen]
    rr=[]
    for name,l,r in periods[:3]:
        for k in items:
            x=main[k][name]
            rr.append([title(k),name,*[f'{z:.3f}' for z in x['mean'][:3]],f"{x['solo']:.2f}",pc(x['joint']),pc(x['game_rate'])])
    table0('방식 기간 연속쌍 4등이상 등수상승 단독회차 합산적중률 게임당적중률',rr)
    add('단독은 균형형과 실험실2가 모두 빗나간 회차에서 실험실1만 당첨된 횟수다. 합산은 세 방식의 30게임 중 하나 이상 당첨된 회차 비율이다.')
    add('## 특정 회차를 제외해도 앞서는가')
    r0=[]
    for label,a,b in periods[:3]:
        for ref in keys[:3]:
            z=check[chosen][label][ref]
            r0.append([title(ref),label,*map(pm,z['delta'][:3]),*map(pm,z['low'][:3]),f"{z['full']}/{b-a}"])
    table0('비교기준 기간 연속차 4등이상차 상승차 최저연속차 최저상위차 최저상승차 두항목우세',r0)
    add('두 항목 우세는 한 회씩 제외한 모든 경우 중 연속 쌍과 4등 이상이 함께 앞서는 경우의 수다. 최저 차이는 후보에서 해당 기준을 뺀 값이다. 두 지표 중 하나라도 동률이면 통과로 세지 않았다.')
    add('### 1219회의 영향')
    table0('비교대상 제외후연속차 제외후4등이상차 제외후등수상승차 제외후당첨회차차',([title(q),*map(pm,check[chosen]['최근50'][q]['ex1219'])] for q in keys[:3]))
    add('이전 실험에서 영향이 컸던 1219회를 뺀 최근 50회 내 비교다. [5회와 10회씩 연달아 제외한 결과](결과/기간제외비교.csv)와 [같은 시드끼리 비교한 결과](결과/시드별비교.csv)도 따로 남겼다.')
    add('### 두 회를 함께 뺀 추가 점검')
    add('결과를 본 뒤 두 회가 함께 영향을 주는지 확인하는 보조 분석을 했다. 제외하는 두 회가 연속일 필요는 없다. 기간 안의 모든 두 회 조합을 평가했고 선발에는 반영하지 않았다. 최저 차이는 각 지표가 가장 불리하게 나온 경우다. 최저 연속 쌍 차이가 같은 조합이 여럿이면 첫 조합만 표시했다.')
    ranks=csv0('최고등수.csv')
    dual=[]
    for label,a,b in periods[:3]:
        left,right=np.triu_indices(b-a,1)
        base={}
        for k in keys[:3]+[chosen,models[-1]]:
            grades=np.array([[int(row[str(n+1105)]) for n in range(a,b)] for row in ranks if row['방식']==k and int(row['시드']) in seeds[:71]])
            assert grades.shape==(71,b-a)
            wins=grades>0
            link=wins[:,:-1]&wins[:,1:]
            higher=link&(grades[:,1:]<grades[:,:-1])
            events=np.stack([np.r_[0,link.sum(0)],(wins&(grades<=4)).sum(0),np.r_[0,higher.sum(0)]],axis=1)
            assert events.sum(0).tolist()==main[k][label]['totals'][:3]
            lost=events.copy()
            lost[:-1,::2]+=events[1:,::2]
            vals=events.sum(0)-lost[left]-lost[right]
            adjacent=right==left+1
            vals[adjacent,::2]+=events[right[adjacent],::2]
            for j in [0,len(left)//2,len(left)-1,*vals.argmin(0)]:
                sub=grades.copy()
                sub[:,[left[j],right[j]]]=0
                both=(sub[:,:-1]>0)&(sub[:,1:]>0)
                assert vals[j].tolist()==[both.sum(),((sub>0)&(sub<=4)).sum(),(both&(sub[:,1:]<sub[:,:-1])).sum()]
            base[k]=vals
        for k in [chosen,models[-1]]:
            for q in keys[:3]:
                diff=base[k]-base[q]
                j=diff[:,0].argmin()
                dual.append([title(k),label,title(q),*map(pm,diff.min(0)),f'{left[j]+a+1105}·{right[j]+a+1105}',f'{(diff[:,0]>0).sum()}/{len(left)}',f'{(diff[:,:2]>0).all(1).sum()}/{len(left)}'])
    table0('후보 기간 기준 최저연속차 최저상위차 최저상승차 연속최저제외회차 연속우세 두항목우세',dual)
    add('### 가장 최근 50회에 대한 차이의 불확실성')
    def span(x,y):return '계산 불가' if x is None else f'{x:+.3f} ~ {y:+.3f}'
    rows=[]
    for ref in keys[:3]:
        for kind,q in check[chosen]['최근50'][ref]['ci'].items():
            rows.append([title(ref),kind if kind!=metric[-1] else '적중률(%p)',f'{q[0]:+.3f}',span(*q[1:3]),span(*q[3:5])])
    table0('비교기준 지표 한시드당차이 95%구간 보정구간',rows)
    add('같은 추첨 회차에서 시드별 차이를 먼저 평균했다. 연속 지표는 49개 전이, 나머지는 50개 회차를 사용했다. 4회까지의 자기상관을 고려한 근사 구간이다. 설정 수와 3개 기준, 4개 지표, 3개 기간에 Bonferroni 보정을 적용했다. 이전 실험까지 모두 포함한 보정은 아니다. 드문 상위 등수에 대한 해석에는 한계가 있다.')
    add('## 새로 만든 원본과 추가 시드')
    rr=[]
    for label,a,b in periods[:3]:
        for k in items:
            v=[r for r in fresh['raw'] if r[1:4]==['기본',label,k]]
            assert len(v)==6
            avg=np.mean([row[4:] for row in v],axis=0)
            rr.append([title(k),label,pc(avg[0]),*[f'{num:.2f}' for num in avg[1:4]],*[f'{num:.2f}' for num in avg[5:10]]])
    table0('방식 기간 적중률 연속쌍 4등이상 등수상승 5등 4등 3등 2등 1등',rr)
    add('위 표는 원본을 여섯 번 다르게 생성했을 때의 평균이다. 71개 시드 합계를 여섯 원본에 걸쳐 평균했다. 각 원본에서 W와 S도 해당 원본으로 다시 뽑았다. 기존 10+95998은 그대로다.')
    comparisons=[]
    for label,a,b in periods[:3]:
        for ref in keys[:3]:
            v=[r for r in fresh['omit'] if r[1:5]==['기본',label,chosen,ref]]
            assert len(v)==6
            comparisons.append([title(ref),label,sum(x[5]>0 and x[6]>0 for x in v),sum(x[9]>0 and x[10]>0 for x in v),min(x[9] for x in v),min(x[10] for x in v)])
    table0('기준 기간 전체우세원본수 한회제외에도우세 최저연속차 최저상위차',comparisons)
    add('### 기본 원본에서 추가 시드 10개')
    for label,a,b in periods[:3]:
        add(f'#### {label}회')
        sc(extra['details'],label,items)
    add('## 추첨 전 조합 구조')
    table0('방식 앞100자체 앞100합산 뒤50자체 뒤50합산 전체자체 전체합산',([title(r[0]),*[f'{q:.4f}%' for q in r[1:]]] for r in power['raw']))
    add("""표는 독립·균등 추첨을 가정하고 각 회차에 선택한 10게임과 세 방식 30게임이 본번호 조합 8,145,060개 중 세 개 이상 맞히는 비율을 계산해 평균한 값이다. 앞선 과거 당첨률과 구분해야 한다.

W, S 및 신규 대표는 한 묶음에서 두 게임이 공유하는 번호가 최대 한 개다. 두 게임이 동시에 네 개 이상 맞으려면 적어도 일곱 개가 추첨돼야 하므로 해당 영역은 겹치지 않는다. 따라서 4등 이상을 한 번이라도 맞힐 확률은 매회 113,500 / 8,145,060으로 모두 약 1.39348%다. 중복 없는 10게임의 1등 확률도 10 / 8,145,060으로 같다. 실제로 맞은 상위 등수 개수 차이의 지속성을 과거 기록만으로 결론 낼 수 없다.""")
    add(f"""## 검산과 보존

기존 세 기준과 두 균등 대조의 과거 성적을 이전 결과와 대조했다. 실험군·대조군을 합쳐 {verified['games']:,}게임의 본번호와 보너스를 따로 판정했다. 한 회씩 제외한 결과는 제외 회차를 미당첨 처리해 다시 계산하고 원래 차이 집계와 대조했다. 추가 시드는 추첨 표본을 늘리지 않는다.

[계획](plan.md) · [원래 시드 집계](결과/기본성적.csv) · [추가 시드 집계](결과/추가성적.csv) · [재생성 후 제외 비교](결과/재생성제외.csv) · [구간 추정](결과/기본구간.csv) · [게임당 일치·번호 재사용](결과/번호범위.csv)

앱 소스와 휴대폰 데이터, 운영 설정은 변경하지 않았다. 앱 빌드, 전체 테스트, 설치는 진행하지 않았다.""")
    return '\n\n'.join(parts)+'\n'
if __name__=='__main__':
    output=report()+'\n'+third()+'\n'+chains()
    with Path('종합결과.md').open('x',encoding='utf-8') as fp:fp.write(output)
    print(len(output),stamp())
