from pathlib import Path
from datetime import datetime,timezone
from assemble import read
from html import escape
from math import sqrt
import hashlib,json

def table(headers,rows):
    return ('<div class="wrap" tabindex="0"><table><thead><tr>'+
            ''.join('<th scope="col">'+escape(str(x))+'</th>' for x in headers)+
            '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+
            '</tbody></table></div>')
def static_table(d):
    c=d['candidates'][d['order'][0]]
    rows=[]
    for grade in range(1,7):
        counts=[sum(x[i]>=grade for x in data) for data in c['data'] for i in (1,2)]
        rows.append([f'{8-grade}등 이상' if grade<6 else '1등',*counts])
    trend=[]
    for start in (18,100,182,264):
        trend.append([f'{start}~{start+81}회',*[sum(x[idx]==6 for x in c['data'][arm][start-2:start+80]) for arm,idx in [(0,1),(0,2),(1,2)]]])
    return ('<h2>전체 344회 적중 횟수</h2>'+table(['구분','A 2세트','A 4세트','B 2세트','B 4세트'],rows)+
            '<h2>구간별 1등 횟수</h2>'+table(['기간','공통 2세트','A 4세트','B 4세트'],trend)+
            '<p>세트별 번호와 압축 과정을 직접 비교하려면 브라우저에서 열어 주세요.</p>')
def controls():
    sweep=list(read('sweep-null.csv'))
    cas=list(read('cascade-null.csv'))
    stable=list(read('stable-null.csv'))
    for series in [sweep,cas,stable]:
        assert all(int(row['trial'])==j for j,row in enumerate(series))
    assert len(stable)==512 and len(cas)==1024
    rows=[]
    def add(label,data,predicate):
        x=sum(predicate(r) for r in data)
        n=len(data);p=x/n;z=1.95996398454
        mid=(p+z*z/(2*n))/(1+z*z/n)
        half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        rows.append([label,f'{x:,} / {n:,}',f'{p*100:.2f}%',f'{max(0,mid-half)*100:.1f}~{min(1,mid+half)*100:.1f}%'])
    for a in ['A','B']:
        add('2단계 · '+a+' 7회 이상과 상승 조건',sweep,lambda t:int(t['gTwo'+a])>=7)
    add('3단계 · A 10회 전부',cas,lambda r:int(r['n10'])>0)
    add('3단계 · B 8회 전부',cas,lambda r:int(r['b8'])>0)
    add('4단계 · A 10회와 B 8회 전부',cas,lambda r:int(r['fourPerfect'])==1)
    add('4단계 · 모든 변형에서도 두 방식 전부',stable,lambda r:int(r['witness'])>0)
    print('Simulated histories',rows)
    return ('<p>맨 앞자리만 매회 0~9 중 하나로 무작위 교체하고, 같은 방식으로 과거 성적이 좋은 설정을 찾았습니다. <b>가상 이력 512개 중 155개</b>에서도 모든 설정 변화를 통과하는 완전 적중 후보가 발견됐습니다.</p>'+
            table(['가상 이력별로 찾은 후보 조건','발견 / 가상 이력','비율','모의 비율 95% 구간'],rows)+
            '<p class="note">후보를 하나 이상 발견한 가상 이력의 비율입니다. 같은 순서의 모의 이력을 여러 방식에서 사용했으므로 행을 합치지 않습니다. 마지막 행은 A의 10회와 B의 8회가 원래 설정, 동점 변경 256개, 기간·동점 동시 변경 1,679,360개에서 모두 맞은 경우입니다. 2단계의 상승 조건은 첫 2세트 4회 적중을 포함합니다.</p>'
            '<p class="note">95% 구간은 가상 이력별 발견 비율의 윌슨 구간입니다. 다음 추첨에서 1등이 될 가능성은 이 비율로 판단할 수 없습니다. 각 추첨의 끝 다섯 자리를 고정한 조건에서 맨 앞 숫자 하나를 균등하게 고르면, 과거 기회 10번과 8번 중 평균 일치 횟수는 각각 1회와 0.8회입니다.</p>')
def checks(d):
    all_rows=list(read('temporal.csv'))
    frozen=list(read('forward-selection.csv'))
    selected=[];family=[]
    for i,kind in enumerate(['단독 점수','가중 합산','2단계','3단계','4단계']):
        first=[]
        for arm in range(2):
            subset=[r for r in all_rows if int(r['arm'])==arm and int(r['tier'])==i]
            lead=min(subset,key=lambda r:int(r['id']))
            first.append(lead)
            if i>=3:
                family.append([kind+' · '+'AB'[arm],lead['id'],len(subset),f"{sum(int(r['test4']) for r in subset)/len(subset):.2f}회"])
        selected.append([kind,*[x[field]+'회' for x in first for field in ['test2','test4']]])
    for action in (0,1):
        selected.append([['안정성 기준 고정','안정성 기준 갱신'][action],*[str(sum(row[j]==6 for row in arm[action]))+'회' for arm in d['forward'] for j in (2,3)]])
    assert all(x=='0회' for row in selected[3:] for x in row[1:])
    starts=next(r for r in frozen if r['active']=='65425947030636' and r['arm']=='0')
    assert int(starts['target'])==335
    print('Time comparison',selected)
    on=list(read('online.csv'))
    byarm=[[x for x in on if int(x['arm'])==i] for i in (0,1)]
    assert all(len(rows)==72 for rows in byarm)
    summary=[['AB'[i],len(rows),max(int(x['all']) for x in rows),sum(int(x['rise']) for x in rows)] for i,rows in enumerate(byarm)]
    return ('<p>일반 번호의 끝 다섯 자리가 맞은 기회는 283~345회에 두 방식 모두 첫 2세트 1번, 첫 4세트는 A 5번, B 4번이었습니다. 아래는 그중 실제로 여섯 자리가 맞은 회차 수입니다.</p>'+
            table(['앞 구간 선정 방식','A 2세트','A 4세트','B 2세트','B 4세트'],selected)+
            '<p>282회까지의 앞 구간에서 가장 많이 맞힌 설정을 먼저 고르고, 동률이면 첫 2세트의 적중 수와 작은 번호를 우선했습니다. 3·4단계에서는 앞 구간 전부를 맞힌 설정 중 최소 번호를 썼습니다. 안정성 기준은 4단계에서 기간과 동점을 바꿔도 전부 맞힌 최소 번호를 고릅니다. 갱신 방식은 새 기회가 끝난 다음 회차부터 다시 골랐습니다.</p>'
            '<aside>매번 다시 고른 A에서 <b>65425947030636번이 처음 선택된 시점은 335회</b>입니다. 마지막 기회인 334회가 이미 끝난 뒤였습니다. 335~345회에는 두 방식 모두 끝 다섯 자리 일치가 없어 이 규칙이 새 기회를 맞힐지 확인할 수 없었습니다.</aside>'
            '<p>맨 앞자리만 시간순으로 선택했습니다. 끝 다섯 자리 자체는 이미 345회까지의 성적으로 고른 결과라 전체 생성기의 독립적인 검증은 남아 있습니다.</p>'
            '<details><summary>계열별로 대표 하나씩 선정한 경우와 매회 갱신 결과</summary>'+
            table(['구분','대표 번호','앞 구간 만점 계열 / 32','후반 4세트 평균'],family)+
            '<p class="note">계열마다 앞 구간 전부를 맞힌 후보 중 최소 번호를 하나씩 사용했습니다. 여러 후보가 같은 추첨을 공유하므로 실제 표본 수는 늘지 않습니다.</p>'+
            table(['구분','매회 갱신 규칙 수','첫 4세트 최대 1등 횟수','모든 구간 상승 규칙 수'],summary)+
            '<p class="note">매회 갱신은 별도 실험입니다. 2~345회에서 과거 16·52·156회 또는 전체 구간의 맨 앞자리 성적에 따라 상위 1·8·32개 규칙을 투표에 사용했습니다. 끝자리 무관과 끝 1~5자리 일치 기준을 나눴습니다.</p></details>')
def unique(d):
    vals=d['counts']
    rows=[[s+' · '+d['base'][i],vals[str(i)]['3'],vals[str(i)]['4']] for i,s in enumerate('AB')]
    return table(['기회 전부를 맞힌 발급 경로','3단계','4단계'],rows)
def build():
    limits=[datetime.fromisoformat(s.replace('Z','+00:00')) for s in Path('times.txt').read_text().splitlines()]
    assert (limits[1]-limits[0]).total_seconds()==1800 and datetime.now(timezone.utc)>=limits[1]
    raw=Path('selected.json').read_text()
    data=json.loads(raw)
    css=Path('../78073164-tens-345/template.html.in').read_text().split('<style>')[1].split('</style>')[0]
    text=Path('template.html.in').read_text()
    for key,value in dict(THEME=css,VIEW=Path('view.js').read_text(),INPUT=raw,STATIC=static_table(data),UNIQUE=unique(data),CHECKS=checks(data),CONTROL=controls()).items():
        tok='@@'+key+'@@'
        assert text.count(tok)==1
        text=text.replace(tok,value)
    assert '@@' not in text
    with open('results.html','x') as out:out.write(text)
    files=sorted(x for x in Path('.').iterdir() if x.is_file() and not x.name.startswith('.'))
    before=Path('../180723005-ten-thousands-345')
    files+=[before/v for v in ('manifest.sha256','rounds.csv','four-stage-paths.csv.gz','cross-paths.csv.gz')]
    files+=[Path('../unified-500-345/history.txt'),Path('../78073164-tens-345/template.html.in')]
    with open("manifest.sha256","x") as out:
        for p in files:print(hashlib.sha256(p.read_bytes()).hexdigest(),p,sep="  ",file=out)
    print("Saved",len(files),"hashes,",len(text),"characters")
if __name__=='__main__':build()
