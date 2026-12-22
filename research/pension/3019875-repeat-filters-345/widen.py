"""Additional, entirely retrospective comparison. Keep the frozen candidate lists intact."""
from display import *

cfg=read('search-plan.json')
settings={}
for line in (ROOT/'widen-list.txt').read_text().splitlines():
    *parts,why=line.split()
    i,g,w,m,a,b,t=map(int,parts)
    settings[i]=dict(family=g,window=w,mode=m,weight=a,mix=b,rule=t,reason=why)

keys=[0,*settings]
fields=('n','seventh','sixth','first','multi','any')
base=defaultdict(dict)
block={k:[{},{}] for k in keys}
def add_entry(k,e,h):
    r=e['round']
    assert e['any']+e['multi']==e['seventh']+e['sixth'] and 0<=e['first']<=e['sixth']<=e['any']<=e['n']
    row={f:e[f] for f in fields}
    row['total']=row['seventh']+row['sixth']
    dest=block[k][h]
    dest[r]=sums([row,dest[r]]) if r in dest else row

for h,c in enumerate(('A','B')):
    for e in csv_rows(c+'.csv'):
        if e['method']==0:add_entry(0,e,h)
for file in ('earlier.csv','backfill.csv'):
    for e in csv_rows(file):
        k=e['method']
        if k in settings:add_entry(k,e,e['panel'])
for e in csv_rows('isolate.csv'):
    if e['id'] in settings and e['round']>=157:add_entry(e['id'],e,e['panel'])
for e in csv_rows('widen.csv'):
    k=e['id'];h=e['panel'];r=e['round']
    if e['n']==8192:
        assert r not in base[k] and h==0
        e['total']=e['seventh']+e['sixth']
        base[k][r]=e
    if k in settings:add_entry(k,e,h)
assert len(base)==288 and all(len(x)==189 for x in base.values())
assert all(len(half)==328 and all(row['n']==n for row in half.values())
           for arms in block.values() for half,n in zip(arms,[20480,24576]))
def summary(x):
    def group(a,b):return sums(x[r] for r in range(a,b+1))
    periods=[group(a,a+62) for a in [157,220,283]]
    values=group(157,345)
    return dict(all=values,periods=periods,rise=all(periods[0][f]<periods[1][f]<periods[2][f] for f in ['any','total']),
        firstRounds=sum(x[r]['first']>0 for r in range(157,346)))
def above(x,y):return all(x[f]>y[f] for f in ('any','total'))
def meets(x,y):return above(x['all'],y['all']) and x['rise']
base_summary=summary(base[0])
screen={k for k in base if meets(summary(base[k]),base_summary)}
initial=set()
for line in (ROOT/'retrospective-selection.txt').read_text().splitlines():
    i,score,*d=map(int,line.split()[:-1])
    if i==3019875:ref=d
    elif d[0]<d[1]<d[2] and d[3]<d[4]<d[5] and d[8]>ref[8] and d[9]>ref[9]:initial.add(i)
assert len(initial)==9 and screen|initial==set(settings)
merged={k:{r:sums([arm[r] for arm in block[k]]) for r in range(18,346)} for k in keys}
def detail(lo,hi):
    result={}
    for k in keys:
        v=sums(merged[k][r] for r in range(lo,hi+1))
        assert v['n']==45056*(hi-lo+1)
        result[k]=dict(all=v,firstRounds=sum(merged[k][r]['first']>0 for r in range(lo,hi+1)))
    return result
early=detail(18,156)
full=detail(18,345)
primary={}
for k in keys:
    e=primary[k]=summary(merged[k])
    e['panels']=[summary(arm) for arm in block[k]]
    e['gain']=above(e['all'],primary[0]['all'])
    e['goal']=meets(e,primary[0])
    e['split']=[meets(z,base_z) for z,base_z in zip(e['panels'],primary[0]['panels'])]
    e['stable']=e['goal'] and all(e['split'])
    e['earlyGain']=above(early[k]['all'],early[0]['all'])
    e['fullGain']=above(full[k]['all'],full[0]['all'])
    e['sixthGain']=e['all']['sixth']>=primary[0]['all']['sixth']
    e['multiGain']=e['all']['multi']>=primary[0]['all']['multi']
    print(k,*(int(e[f]) for f in ('gain','goal','stable','earlyGain','fullGain','sixthGain','multiGain')),
          pct(e['all']),num(e['all']),num(e['all'],'sixth'),e['all']['first'],*[pct(v) for v in e['periods']])
for f in fields:
    assert primary[0]['all'][f]==read('filters.json')['primary'][0]['all'][f]
    assert primary[17047272]['all'][f]==read('effects.json')['primary']['17047272']['all'][f]
stable=[k for k in settings if primary[k]['stable']]
print('initial, screen, stable',len(initial),len(screen),stable)
ci=compare(merged,stable,[0],['any','total','sixth','multi']) if stable else {}
save('widen.json',dict(settings=settings,initial=sorted(initial),screen=sorted(screen),primary=primary,early=early,full=full,stable=stable,intervals=ci))

def desc(k):
    if k==0:return '3019875 원본'
    e=settings[k]
    return f"<b>{k}</b><small>{cfg['families'][e['family']-1]} · {e['window']}회</small>"
def yes(x):return '<strong>충족</strong>' if x else '—'
def names(ids):return ', '.join(map(str,ids)) if ids else '없음'
stages=table(['방법','두 평균 개선','두 지표 증가','A 모두 충족','B 모두 충족','6등 이상 유지','18~156회 평균 개선'],[
    [desc(k),yes(e['gain']),yes(e['rise']),yes(e['split'][0]),yes(e['split'][1]),yes(e['sixthGain']),yes(e['earlyGain'])] for k,e in primary.items() if k])
setup=table(['방법','반복 조건','모드','가중 추출','혼합 비율','1,024개 통과','8,192개 통과'],[
    [desc(k),cfg['filters'][e['rule']],e['mode'],str(e['weight'])+'%',str(e['mix'])+'%',yes(k in initial),'재사용' if e['reason']=='reuse' else yes(k in screen)] for k,e in settings.items()])
split=[{k:dict(all=e['periods'][j]) for k,e in primary.items()} for j in range(3)]
panels=table(['방법','시드','157~219회','220~282회','283~345회','전체 당첨률','전체 세트¹'],[
    [desc(k),'AB'[j]]+[pct(row)+'<small>'+num(row)+'세트</small>' for row in z['periods']]+[pct(z['all']),num(z['all'])]
    for k,e in primary.items() for j,z in enumerate(e['panels'])])
html('widen.html','당첨 회차와 당첨 세트가 모두 늘었을까?','연금복권 720+　·　추가 사후 비교',f"""
<aside>두 시드 그룹 각각에서 두 평균이 원본보다 높고 세 구간에서도 두 지표가 연속으로 상승한 후보 <b>{names(stable)}</b></aside>
<p>157~345회 결과를 보고 방법을 좁혔다. 추첨이 같은 상황에서 난수를 바꿨을 때의 일관성을 살핀 결과다. 실제 다음 회차의 성과는 확인할 수 없다.</p>
<p>288개 중 1,024개 시드로 조건을 만족한 9개를 남겼다. 그중 이미 45,056개로 집계한 17047272번의 결과는 재사용했다. 나머지 287개를 A의 첫 8,192개 시드에서 비교해 조건을 만족한 {len(screen)}개까지 합쳐 중복을 뺀 {len(settings)}개를 확인했다. A는 20,480개, B는 선정에 쓰지 않은 24,576개다.</p>
<h2>첫 4세트 · 157~345회</h2>
<p>1세트 이상 당첨된 묶음의 비율과 7등 이상 세트 수를 함께 본다. 방식당 8,515,584묶음, 독립 추첨은 189회다.</p>
{stages}{periods(split,keys,desc)}{units}
{rates(primary,keys,desc)}
{more('원건수',raw(primary,keys,desc))}{more('각 시드 그룹별 세 구간 실적',panels)}{more('후보별 설정과 비교 경로',setup)}
<h2>대상 구간을 넓히면</h2><p>앞선 18~156회는 후보 선택에 쓰지 않았다. 첫 17회는 생성에 필요한 이력으로 사용했다. 이전 실험에 사용한 과거 추첨이므로 이 표도 탐색 단계의 결과다.</p>
<h3>18~156회</h3>{rates(early,keys,desc)}<h3>18~345회 전체</h3>{rates(full,keys,desc)}
{more('연속 상승 사례의 원본 대비 차이 및 구간','<p>1,000묶음당 차이를 회차별로 계산해 연속 9회 블록을 10만 번 재표집했다. 보정은 이 표 안의 비교에만 적용했다. 후보를 찾은 모든 과정을 반영한 신뢰구간은 아니다.</p>'+uncertainty(ci,stable,desc)) if ci else ''}
<p>사전 선별 명단과 최종 검증 명단은 변경하지 않았다. <a href="effects.html">출현 간격과 반복 조건을 분리한 비교</a></p>""")
