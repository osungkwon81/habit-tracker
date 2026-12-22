"""Publish after both simulations stop. All results remain local and retrospective."""
from digest import *
from html import escape

D=read('measured.json')
models={int(i):x for i,x in D['models'].items()}
primary,high,preTrend,trendTop=D['leaders']
choice=list(dict.fromkeys([trendTop,54063597,54457066,50009901,40315309,high,preTrend,primary,51091392]))
plan=read('plan.json')
fam=plan['families']
def simulations():
    main=list(rows("null.csv"))
    second=list(rows("trend-null.csv"))
    def rates(s,field,limit):
        hits=sum(q[field]>=limit for q in s)
        return dict(n=len(s),hits=hits,rate=100*hits/len(s),mean=statistics.mean(q[field] for q in s))
    for sample in [main,second]:
        assert [row['trial'] for row in sample]==list(range(len(sample))) and all(row['seconds']>0 for row in sample)
    assert all(row['bestFull']==max(row['bestFree'],row['bestForced']) for row in main)
    assert all(0<=row['strict']<=min(row['up63'],row['up82'])<=row['both50']<=row['over50'] for row in second)
    assert all(row['strictHigh']<=row['highAll'] and (row['strictHigh']>=165)==bool(row['strict']) for row in second)
    print('Random history totals',len(main),len(second))
    out=dict(
        above=rates(main,'bestFull',165),top=rates(main,'bestFull',models[high]['all'][5]),
        chosen=rates(main,'chosenLater',95),max32=rates(main,'bestLater32',96),
        trendAny=rates(second,'strict',1),trendHigh=rates(second,'strictHigh',models[trendTop]['all'][5]),
        trendCount=rates(second,'strict',D['trendGrid']['strict']),
        trendPre=rates(second,'winnerLater',95),trendMax32=rates(second,'highLater32',95),
        seconds=[sum(q['seconds'] for q in s) for s in (main,second)])
    for k,e in out.items():
        if isinstance(e,dict):print(k,e['hits'],e['n'],round(e['rate'],2))
    return out
def nm(i):return f'<b>{i}</b>'
def pct(x,n):return f"{100*x/n:.2f}%"
def tab(titles,values):
    def tr(items,tag):return '<tr>'+''.join(f'<{tag}>{x}</{tag}>' for x in items)+'</tr>'
    return '<div class="wrap"><table><thead>'+tr(titles,'th')+'</thead><tbody>'+''.join(tr(x,'td') for x in values)+'</tbody></table></div>'
def fold(name,content):return '<details><summary>'+name+'</summary>'+content+'</details>'
def runs(x,n):return ' → '.join(f'{v}' for v in x)+f'<small>각 {n}회</small>'
def stat(k,part,n):
    v=models[k][part][-1]
    return f'{pct(v,n)}<small>{v} / {n}</small>'
def profile(ids):
    out=[]
    for i in ids:
        z=models[i];p=z['setup'];eq=z.get('sameFinal',i)
        out.append([nm(i)+(f'<small>{eq}번과 최종 동일</small>' if i!=eq else ''), '제외' if p['force'] else '자율',
            stat(i,'all',328),runs(z['quarters'],82),stat(i,'late',189),runs(z['thirds'],63),stat(i,'from2',344)])
    return tab(['방식','직전 숫자','18~345회','긴 구간 적중 수','157~345회','후반 적중 수','2~345회'],out)
def method(e):
    p=e['setup']
    def block(label,suffix):
        return f"{fam[p[label]]} {p['window'+suffix]}회"+(' 역순' if p['reverse'+suffix] else '')
    return block('group',''),block('second','2'),(f"{p['remain']}개 남을 때" if p['remain'] else plan['plans'][p['layout']])
def recipe(ids):
    return tab(['방법','앞 단계','뒤 단계','점수 변경'],[[nm(i),*method(models[i])] for i in ids])
def interval_table(tag,ids):
    values=[]
    for i in ids:
        e=D['bands'][tag][str(i)]
        def pair(k):return ' ~ '.join(f'{v:+.2f}' for v in e[k])
        values.append([nm(i),stat(i,'early',139),stat(i,'late',189),f"{e['delta']:+.2f}",pair('ci95'),pair('adjusted')])
    return tab(['방식','선별 139회','이후 189회','기준 차이','95% 구간','32개 보정 구간'],values)
def robust(ids):
    out=[]
    for i in ids:
        t=models[i]['tie'];nb=models[i]['nb']
        if not t or not nb:continue
        out.append([nm(i),f"{t['low']} ~ {t['high']}",f"{t['over']} / 256",f"{t['strict']} / 256" if t['strict']!=None else '—',
            f"{nb['over']} / 80",f"{nb['strict']} / 80",f"{nb['median']:g} / 328"])
    return tab(['방식','동점 변경 적중 수','50% 초과','상승 조건도 충족','기간 변경 50% 초과','상승 조건도 충족','기간 변경 중앙값'],out)
def nulltable(sim):
    tests=[('기본 탐색에서 50%를 넘긴 방식 존재','above'),('기본 탐색에서 173회 이상 적중','top'),
           ('기본 탐색 사전 1위가 이후 189회에서 50% 초과','chosen'),
           ('기본 탐색 사전 32개 중 96회 이상 적중한 방식 존재','max32'),
           ('추가 탐색에서 두 구간의 상승 조건과 50% 초과를 모두 달성','trendAny'),
           ('상승 조건을 충족하고 167회 이상 적중','trendHigh'),('상승 조건을 충족한 설정이 26개 이상','trendCount'),
           ('추가 탐색 사전 1위가 이후 189회에서 50% 초과','trendPre'),
           ('추가 탐색 사전 32개 중 95회 이상 적중한 방식 존재','trendMax32')]
    return tab(['무작위 이력에서 관찰한 결과','해당 이력','비율'],[[name,f"{sim[k]['hits']} / {sim[k]['n']}",f"{sim[k]['rate']:.2f}%"] for name,k in tests])
def options():
    out='';shown=set()
    for label,group in [('주요 비교',choice),('상승 조건 충족',D['passed']),('기본 탐색 50% 초과',D['above']),('기본 탐색 사전 후보',D['initial']),
                        ('추가 탐색 사전 후보',D['trend']),('기타 계열별 사례',list(models))]:
        out+=f'<optgroup label="{label}">'
        for i in group:
            if i in shown:continue
            shown.add(i)
            p=models[i]['setup']
            out+=f'<option value="{i}">{i} · {fam[p["group"]]} · '+('직전 제외' if p['force'] else '자율')+'</option>'
        out+='</optgroup>'
    return out
def main():
    results=simulations()
    initial=D['initial'];trend=D['trend']
    context={'digits':D['endings'],'models':{i:dict(path=m['path'],spec=list(method(m)),force=m['setup']['force'],locked=m['locked'],passed=m['passed']) for i,m in models.items()}}
    values=dict(
        DATA=json.dumps(context,ensure_ascii=False,separators=(',',':')),OPTIONS=options(),
        PROFILES=profile([trendTop,54063597,54457066,50009901,40315309,high,preTrend,primary]),
        DETAIL=fold('상승 조건을 통과한 26개 설정과 중복 결과',profile(D['passed']))+
            fold('통과한 설정이 단계별로 사용한 점수',recipe(D['passed']))+
            fold('처음 탐색한 251,867개 경로 중 50% 초과 6개',profile(D['above'])),
        STABILITY=robust(choice),
        CONFIDENCE=fold('기본 탐색 · 156회에 고정한 대표 32개',interval_table('initial',initial))+
            fold('추가 탐색 · 156회에 고정한 대표 32개',interval_table('trend',trend)),
        NULL=nulltable(results),SIMTREND=f"{results['trendAny']['rate']:.1f}%",SIMNUMBER=str(results['trendAny']['n']),
        SIMHITS=str(results['trendAny']['hits']))
    source=(ROOT/'view.html.in').read_text()
    for key,value in values.items():
        assert '@@'+key+'@@' in source
        source=source.replace('@@'+key+'@@',value)
    assert '@@' not in source and source.count('<table>')==source.count('</table>')
    with (ROOT/'ending.html').open('x',encoding='utf-8') as f:f.write(source)
    save('calibration.json',results)
    with (ROOT/'manifest.sha256').open('x') as out:
        for path in sorted(ROOT.iterdir()):
            if path.is_file() and path.name!='manifest.sha256':out.write(digest(path.name)+'  '+path.name+'\n')
    print("ending.html",len(context['models']),"methods")
if __name__=='__main__':main()
