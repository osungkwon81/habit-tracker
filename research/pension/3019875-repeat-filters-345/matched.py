"""Direct, matched-seed comparison of the two shape choices found by Widen and three controls."""
from display import *
meta=(ROOT/'matched-plan.txt').read_text().splitlines()
extra=[int(line.split()[0]) for line in meta[1:6]]
assert extra==[17020404,17044980,17069556,17094132,17118708]
for item in meta[6:]:
    fingerprint,name=item.split('  ')
    assert digest(ROOT/name)==fingerprint
n=int((ROOT/'validation-timing.txt').read_text().split()[0])
ids=[0,1,2,3,4,*extra]
inputs={k:[{},{}] for k in ids}
events={k:set() for k in ids}
total_fields=('n','seventh','sixth','multi','first','any','total')
for file in ['validation','matched']:
    for row in csv_rows(file+'.csv'):
        k,h,r=row.pop('method'),row.pop('half'),row.pop('round')
        if k not in ids:continue
        assert (k in extra)==(file=='matched') and r not in inputs[k][h]
        assert row['n']==n//2==row['pairs'] and row['any']+row['multi']==row['seventh']+row['sixth']
        assert 0<=row['first']<=row['sixth']<=row['any']<=row['n']
        row['total']=row['any']+row['multi']
        inputs[k][h][r]={f:row[f] for f in total_fields}
    for e in csv_rows(file+'-first.csv'):
        k,r,s,p=map(e.get,['method','round','offset','slot'])
        if k not in ids:continue
        assert 157<=r<=345 and 1<=p<=4 and (s-350000000)%433==0 and 0<=(s-350000000)//433<n
        if k in extra[:4] or k in (1,2,3):
            rule=extra.index(k) if k in extra else k
            assert signature(r) in [range(5),range(4),range(3),(1,2)][rule]
        assert (r,s) not in events[k]
        events[k].add((r,s))
def measure(data):
    terms=[sums(data[r] for r in range(start,start+63)) for start in (157,220,283)]
    return dict(periods=terms,all=sums(terms),rise=all(terms[0][f]<terms[1][f]<terms[2][f] for f in ('any','total')))
def gain(a,b):return all(a['all'][f]>b['all'][f] for f in ('any','total'))
combined={}
stats={}
for k in ids:
    assert all(sorted(half)==list(range(157,346)) for half in inputs[k])
    q=combined[k]={r:sums(arm[r] for arm in inputs[k]) for r in range(157,346)}
    count=Counter(r for r,s in events[k])
    assert all(row['n']==n and row['first']==count[r] for r,row in q.items())
    e=stats[k]=measure(q)
    e['halves']=[measure(arm) for arm in inputs[k]]
    e['gain']=gain(e,stats[0])
    e['stable']=e['rise'] and e['gain'] and all(part['rise'] and gain(part,b) for part,b in zip(e['halves'],stats[0]['halves']))
    e['kept']=len(events[k]&events[0])
    e['firstRounds']=len(count)
    e['possible']=189-sum(signature(r) not in [range(5),range(4),range(3),(1,2),range(5)][extra.index(k) if k in extra else k] for r in q)
    t=e['all']
    print(k,*(round(rate(t,f),4) for f in ['any','total','seventh','sixth','multi']),t['first'],e['firstRounds'],e['kept'],
        e['stable'],[pct(b) for b in e['periods']],[num(b) for b in e['periods']])
ci=compare(combined,extra,[0,4],['any','total','sixth','multi','seventh'])
save('matched.json',dict(n=n,stats=stats,intervals=ci))
for k in (17118708,17069556):print(k,ci[f'{k}/0/any'],ci[f'{k}/0/total'],ci[f'{k}/0/sixth'])
def fmt(k):
    if k not in extra:return label(k)
    title=['반복 제한 없음','3회 이상 반복 제외','3회 이상 반복 및 3쌍 제외','1쌍·2쌍만 허용','3회 이상 반복 시 60% 재추출'][extra.index(k)]
    return f'<b>{k}</b><small>{title}</small>'
focus=[0,17118708,17069556]
reported=[0,*extra,4]
views=[{i:dict(all=e['periods'][j]) for i,e in stats.items()} for j in range(3)]
detail=table(['방법','원본보다 당첨 횟수','원본보다 당첨 세트','1등 가능 회차','같은 1등 유지','1등 추가','1등 누락'],[
    [fmt(k),f"{(stats[k]['all']['any']-stats[0]['all']['any'])/n:+.2f}회",
     f"{(stats[k]['all']['total']-stats[0]['all']['total'])/n:+.2f}세트",
     f"{stats[k]['possible']} / 189",stats[k]['kept'],len(events[k]-events[0]),len(events[0]-events[k])]
     for k in [1,2,3,*extra]])
def avgs(keys):
    return table(['방법','당첨 회차','7등 이상 세트','7등만','6등 이상','두 세트 동시 당첨'],[
        [fmt(k)]+[f"{stats[k]['all'][f]/n:.2f}" for f in ('any','total','seventh','sixth','multi')] for k in keys])
def no_win(keys):
    out=[]
    for k in keys:
        q=stats[k]['all']
        zero=q['n']-q['any']
        single=q['any']-q['multi']
        assert zero+single+q['multi']==n*189 and single+2*q['multi']==q['total']
        up=sum(combined[k][r]['any']>combined[0][r]['any'] for r in combined[k])
        down=sum(combined[k][r]['any']<combined[0][r]['any'] for r in combined[k])
        out.append([fmt(k),f"<b>{100*zero/q['n']:.3f}%</b>",f"{zero/n:.2f}회",f"{single/n:.2f}회",
            f"{q['multi']/n:.2f}회",f"{(q['any']-stats[0]['all']['any'])/n:+.2f}회",
            '기준' if not k else f"{up}회 / {down}회"])
    return table(['방법','모두 미당첨','0세트','1세트 당첨','2세트 당첨','미당첨 감소','유리 / 불리'],out)
def trend():
    return table(['방법','시드','157~219회','220~282회','283~345회','두 지표 연속 증가'],[
        [fmt(k),['짝수','홀수'][h]]+[pct(row)+'<small>'+num(row)+'세트</small>' for row in z['periods']]+['예' if z['rise'] else '—']
        for k in reported for h,z in enumerate(stats[k]['halves'])])
w=read('widen.json')
assert {int(k) for k,v in w['primary'].items() if v['stable'] and v['sixthGain'] and v['multiGain']}==set(focus[1:])
def old(group):
    return rates({i:w[group][str(i)] for i in focus},focus,fmt)
def names(keys):return ', '.join(str(k) for k in keys) or '없음'
def eligible(k):
    q=stats[k]
    return q['stable'] and all(q['all'][f]>=stats[0]['all'][f] for f in ('sixth','multi'))
good=names(k for k in focus[1:] if eligible(k))
other=names(k for k in extra if k not in focus and eligible(k))
html('matched.html','첫 4세트에서 얼마나 더 맞았을까?','연금복권 720+　·　최근 32회의 끝자리 출현 간격',f"""
<aside><b>두 후보 중 새 시드에서도 조건을 모두 유지한 번호　{good}</b><br>같은 방식을 쓴 세 가지 추가 비교 중 조건을 만족한 번호　{other}</aside>
<p>두 당첨 지표가 모두 원본보다 높고 63회씩 세 구간에서도 모두 증가하는지 확인했다. 시드를 홀수·짝수 순번으로 나눠 각 그룹에도 이 조건을 적용했다. 전체 6등 이상과 두 세트 동시 당첨도 원본 이상인지 확인했다.</p>
<p>이 두 후보는 157~345회 결과를 보고 선별했다. 난수만 새로 바꿔 비교한 결과이므로 다음 회차의 성과를 보장하지 않는다.</p>
<h2>매주 네 세트씩 189회 구매했다고 가정한 평균</h2>
<p>한 주에 2세트가 당첨됐다면 당첨 회차 1회와 당첨 세트 2개로 센다. 1등은 드물어 아래 별도 표에 전체 일치 건수를 표시했다.</p>
{avgs(focus)}
<h2>네 세트 모두 미당첨인 주는 얼마나 줄었나</h2>
{no_win(focus)}
<p><a href="coverage.html"><b>세 번째 세트의 끝자리까지 다르게 발급하면 어떻게 달라질까? →</b></a></p>
<p>0·1·2세트의 평균 횟수를 합치면 반올림 전 189회다. ‘유리 / 불리’는 같은 추첨에서 한 세트 이상 맞은 비율이 원본보다 높은 회차와 낮은 회차 수다. 동률은 제외했다.</p>
<p>이번 실험에서는 4세트가 서로 다른 끝자리 3개를 포함한다. 끝자리 열 개가 각각 같은 확률로 나오면 이 중 7개는 네 세트가 모두 빗나간다. 과거에 맞은 비율이 달라도 새 추첨의 미당첨 확률은 이 가정에서 70%다.</p>
{more('모든 비교 방식의 미당첨 횟수',no_win(ids))}
<h2>63회씩 나눈 변화</h2>
{periods(views,focus,fmt)}
<p>위쪽은 당첨 회차 비율, 아래쪽은 1,000묶음당 당첨 세트 수다.</p>
<h2>3019875번과 처음 요청한 필터</h2>
<p>다음 표들은 모두 같은 157~345회, 새 시드 {n:,}개를 사용했다. 방식마다 {n*189:,}묶음을 생성했다. 독립적인 추첨은 189회다.</p>
{rates(stats,[0,1,2,3,4],fmt)}{units}
<h2>끝자리에 출현 간격을 적용하고 반복 조건만 바꾼 결과</h2>
<p>0부터 9까지 각 끝자리가 최근 32회에서 마지막으로 나온 뒤 몇 회가 지났는지 계산한다. 긴 간격에는 가중치를 주고 과거에 똑같은 간격이 자주 관측됐다면 가중치를 줄인다. 이 방식으로 끝자리를 추출하는 비율은 60%다. 끝에서 두 번째 자리는 과거 유사 구간을 참고한다. 두 번째와 세 번째 세트의 끝 한 자리만 같다.</p>
{rates(stats,reported,fmt)}
{more('모든 비교의 189회 평균',avgs(ids))}{more('반복 조건별 세 구간 비교',periods(views,reported,fmt))}{more('시드 그룹별 재현 여부',trend())}
{more('전체 집계 건수',raw(stats,ids,fmt))}
<h2>당첨 횟수 차이와 1등 유지</h2>
<p>당첨 횟수와 당첨 세트 차이는 189회 평균이다. 1등 가능 회차는 그 회차 1등의 여섯 자리가 반복 조건을 통과한 추첨 수다. 1등 유지·추가·누락은 회차와 시드를 함께 비교한 전체 건수다.</p>
{detail}
<h2>회차에 따른 불확실성</h2>
<p>아래는 1,000묶음당 차이다. 189개 회차별 차이를 연속 9회 단위로 10만 번 재표집했다. 95% 구간에 0이 들어가면 실제로 개선되었다고 판단하기 어렵다. 보정은 아래 50개 비교에 한정되므로 전체 후보 탐색에 따른 선택 편향이 남는다.</p>
{more('원본·무작위 대비 차이와 95% 구간',uncertainty(ci,extra,fmt))}
<h2>전체 이력으로 넓혀 본 결과</h2>
<p>여기부터는 앞서 비교한 시드 45,056개다. 1~17회는 첫 생성에 필요한 이력으로 사용했다. 앞선 18~156회는 이번 두 후보를 고를 때 사용하지 않았다. 기존에 여러 차례 분석한 과거 자료다.</p>
<h3>18~156회</h3>{old('early')}<h3>18~345회</h3>{old('full')}
<p><a href="comparison.html">12개 계열 비교</a>　·　<a href="widen.html">두 후보의 선별 과정</a>　·　<a href="filters.html">동일 숫자 필터 3종</a></p>""")
