from display import *
old=read("widen.json")
keys=[0,17118708,17069556]
data={k:[{},{}] for k in keys}
for e in csv_rows("coverage.csv"):
    k,h,r=e.pop('method'),e.pop('panel'),e.pop('round')
    assert e['n']==[20480,24576][h] and e['multi']==e['pairs']==0 and e['any']==e['seventh']+e['sixth']
    assert r not in data[k][h]
    e['total']=e['any']
    data[k][h][r]=e
assert all(sorted(row)==list(range(18,346)) for blocks in data.values() for row in blocks)
byDraw={k:{r:sums(h[r] for h in data[k]) for r in range(18,346)} for k in keys}
def group(lo,hi,name):
    rows={}
    for k in keys:
        ref=old[name][str(k)]
        series=[byDraw[k][r] for r in range(lo,hi+1)]
        obs=sums(series)
        assert obs['n']==ref['all']['n']==45056*(hi-lo+1)
        rows[k]=ref
        rows[-k-1]=dict(all=obs,firstRounds=sum(row['first']>0 for row in series))
        print(name,k,'four digits',pct(obs),num(obs),num(obs,'seventh'),num(obs,'sixth'),obs['first'],
              'vs pair',pct(ref['all']),num(ref['all']),num(ref['all'],'sixth'),ref['all']['first'])
    return rows
p=group(157,345,'primary')
allp=group(18,345,'full')
e=group(18,156,'early')
def title(i):
    k=-i-1 if i<0 else i
    return f"<b>{k or 3019875}</b><small>"+('서로 다른 끝자리 4개' if i<0 else '끝자리 3개 · 한 쌍')+'</small>'
def misses(group):
    return table(['방식','모두 미당첨','1세트 당첨','2세트 당첨','1세트 이상','7등 이상¹'],[
        [title(i),f"{100-rate(row['all'],'any')/10:.3f}%",f"{(row['all']['any']-row['all']['multi'])*100/row['all']['n']:.3f}%",
        pct(row['all'],'multi'),pct(row['all']),num(row['all'])] for i,row in group.items()])
def gap(group):
    return table(['방식','당첨 회차 차이','당첨 세트 차이','6등 이상 차이','동시 당첨 차이'],[
        [title(k)]+[f"{(group[-k-1]['all'][f]-group[k]['all'][f])/45056:+.2f}" for f in ('any','total','sixth','multi')] for k in keys])
html('coverage.html','4세트 모두 미당첨인 주를 줄이려면','연금복권 720+　·　끝자리 한 쌍과 네 자리 분산 비교',f"""
<aside><b>마지막 숫자 4개를 서로 다르게 하면 일반 당첨번호로 2세트가 동시에 맞는 경우가 없어진다.</b> 한 회에 한 세트라도 당첨될 가능성과 총 당첨 세트 수를 구분해서 비교했다.</aside>
<p>345회까지의 이력과 같은 45,056개 시드를 사용했다. 회차마다 앞선 추첨만 사용했다. 원본과 두 사후 후보에서 세 번째 세트의 끝자리 중복을 없애고 네 끝자리를 모두 다르게 했다. 숫자 자체의 반복 조건은 각 방법에서 그대로 유지했다. 보너스는 제외했다.</p>
<h2>157~345회 · 이전 실험과 같은 189회</h2>{misses(p)}{units}
<h3>끝자리 세 개에서 네 개로 바꿨을 때 189회 평균 차이</h3>{gap(p)}
<h3>등수별 결과</h3>{rates(p,p,title)}
{more('원건수',raw(p,p,title))}
<h2>18~345회 전체</h2>{misses(allp)}{rates(allp,allp,title)}
{more('앞선 18~156회의 결과',rates(e,e,title))}
<h2>다음 추첨에서의 의미</h2>
<p>10개 끝자리가 균등하게 추첨되면 세 개를 고를 때 모두 빗나갈 확률은 70%, 네 개면 60%다. 네 세트 모두 끝자리를 다르게 하면 한 번 이상 당첨될 확률은 40%이고 2세트 동시 당첨 확률은 0%다. 한 쌍을 둘 때는 각각 30%와 10%다.</p>
<p>당첨 세트의 기댓값은 두 방식 모두 4세트당 0.4세트다. 네 번호의 끝 두 자리는 모두 다르므로 6등 이상 이론 확률은 두 방식 모두 4%다. 모든 조를 세트로 사는 경우 1등도 같은 네 번호 수를 유지한다. 실제 구매 내역과 보너스는 집계에 포함하지 않았다.</p>
<p><a href="matched.html">두 후보와 3019875번의 상세 비교</a></p>""")
