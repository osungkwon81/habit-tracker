"""Combined description of the two new seed panels. No additional model selection."""
from output import *

data=stat.read('primary.json')['primary']
results=stat.read('results.json')
rep=results['replication']
merged={}
for k in ALL:
    x,y=data[str(k)],rep[str(k)]
    all_counts=stat.add([x['all'],y['all']])
    blocks=[stat.add(t) for t in zip(x['periods'],y['periods'])]
    events_both=x['firstEvents']+y['firstEvents']
    assert all_counts['n']==8515584 and all_counts['first']==len(events_both)
    merged[k]=dict(all=all_counts,periods=blocks,trend={f:dict(rising=stat.rising(blocks,f)) for f in ('any','total')},
                   firstDraws=len({e['round'] for e in events_both}),keptBase=x['keptBase']+y['keptBase'])
    if k in IDS:
        merged[k]['switches']=[sum(t) for t in zip(x['switches'],y['switches'])]
        assert merged[k]['switches'][5]-merged[k]['switches'][6]==all_counts['any']-merged[BASE]['all']['any']
assert results['coverage']['any']==0 and results['coverage']['base']==0
assert all(merged[k]['periods'][2]['any']<merged[0]['periods'][2]['any'] for k in [BASE]+IDS)
layout=[0,BASE,*IDS,-1]
assert stat.digest(HERE/'comparison.html')==results['sha256'][HERE.name+'/comparison.html']
head=(HERE/'comparison.html').read_text().split('<body>')[0]
html=head+f"""<body><main><header><span>연금복권 720+　·　새 시드 두 그룹 합산</span><h1>첫 네 세트의 당첨 흐름</h1></header>
<div class="lead"><b>전체 189회는 3019875번, 최근 63회는 현재 앱이 앞섰다.</b>
<br>혼합 후보 중 35590041번이 30.66%로 가장 높았다. 3019875번의 30.89%에는 미치지 못했다. 1차에서 살펴본 144개 중 세 구간 내내 당첨 빈도가 높아진 후보는 없었다.</div>
<p>매회 네 세트를 발급했을 때 한 세트 이상 당첨된 비율을 비교했다. 1~156회는 준비와 선별에 사용했다. 157~345회는 45,056개 시드로 방법별 8,515,584묶음을 재생했다. 실제 추첨은 189회이며 같은 회차를 반복 생성한 결과다.</p>
<h2>63회씩 나눠 본 결과</h2>
{chart(merged,[0,BASE,35590041])}
<p>각 칸의 위는 한 세트 이상 당첨된 묶음 비율, 아래는 1,000묶음당 당첨 세트 수다. 그래프의 세로축은 28~34%다.</p>
{periods(merged,layout)}
<h2>등수별 비교</h2>
<p>¹ 네 세트씩 1,000번 발급했을 때의 평균 세트 수다. 7등만과 6등 이상을 합치면 당첨 세트 수다. 2세트 동시 당첨은 1세트 이상 당첨에 포함된다.</p>
{rates(merged,layout)}
<p>일반 여섯 자리 번호를 1~5조로 구매하는 세트 기준이다. 1등은 6등 이상에 포함되며 보너스는 제외했다. 같은 회차에서 여러 시드가 1등 번호를 맞혀도 해당 회차는 한 번만 센다.</p>
{details('환산 전 집계 건수',raw(merged,layout))}
<h2>3019875번의 전략을 바꾸면</h2>
{trade_table(merged)}
<p>35590041번은 기준의 1등 일치 38건 중 30건을 유지하고 13건을 새로 얻었다. 반면 한 세트 이상 당첨된 묶음은 기준보다 20,282건 줄었다. 1등 일치가 드물고 시드 그룹마다 순위도 바뀌었다. 과거 수치만으로 다음 추첨에서 유리하다고 판단하기 어렵다.</p>
<p><a href="comparison.html">시드별 결과 · 144개 후보 · 345회 · 구간 추정 자세히 보기 →</a></p></main></body></html>"""
with (HERE/'overview.html').open('x',encoding='utf-8') as file:file.write(html)
save('combined.json',merged)
