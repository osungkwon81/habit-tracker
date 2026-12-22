"""Single offline report. Run once after both simulation logs are closed."""
from summary import *
from additional import strict

D=read("measured.json")
X=read("additional.json")
C=read('chart-data.json')
model={int(k):v for k,v in (D['methods']|X['models']).items()}
settings={int(k):v for k,v in (D['settings']|X['settings']).items()}
effect={int(k):v for k,v in D['effects'].items()}
families={int(k):v for k,v in D['families'].items()}
active=list(D['active'].values())
locked=[f['locked'] for f in families.values()]
post=[f['post'] for f in families.values()]
original=[f['anchor'] for f in families.values()]
peak=X['passed'][0]
group=X['summary']['best']
primary=D['count']['post']
assert peak==78073164 and group==78070857
names=['① 6개에서 교체','② 교체 시점 변경','③ 합의 우대','④ 탈락 숫자 복구','⑤ 최근 실적 반영','⑥ 직전 숫자 조건부 제외','①+⑤ 단계별 실적 반영']
main=[A,B,*active,SIX,peak]
C['sets'].update(X['sets'])
assert {int(k) for k in C['sets']}==set(model)
def label(i):
    if i==A:return '기준 A'
    if i==B:return '기준 B'
    if i==SIX:return '①+⑤ 6개 전환'
    if i==primary:return '①+⑤ 7개 전환'
    if i==peak:return '①+⑤ 추가 최고'
    if i==group:return '추가 묶음 대표'
    if i==OFF:return '최근 실적 제거'
    if i>=78000000:return '①+⑤ 추가'
    return names[settings[i]['family']-1]
def tag(i):
    return f'<b>{i}</b><small>{label(i)}</small>'
def pct(x,n):
    return f'{100*x/n:.2f}%'
def stat(i,part='overall'):
    d=model[i][part];k=d['stages'][-1]
    return f"<b>{pct(k,d['n'])}</b><small>{k}/{d['n']}</small>"
def table(head,lines):
    row=lambda v,cell:'<tr>'+''.join(f'<{cell}>{x}</{cell}>' for x in v)+'</tr>'
    return '<div class="wrap"><table><thead>'+row(head,'th')+'</thead><tbody>'+''.join(row(v,'td') for v in lines)+'</tbody></table></div>'
def more(name,content):
    return '<details><summary>'+name+'</summary>'+content+'</details>'
def ordered(values):
    nums=' → '.join(map(str,values))
    return f'<strong>{nums}</strong>' if asc(values) else nums
def profiles(ids):
    return table(['방식','18~345회','82회씩 적중 수','157~345회','63회씩 적중 수','2~345회','86회씩 적중 수'],[
        [tag(i),stat(i),ordered(model[i]['periods']),stat(i,'late'),ordered(model[i]['latter']),stat(i,'from2'),ordered(model[i]['quarters'])] for i in ids])
def stages(ids):
    return table(['방법','9개','8개','7개','6개','5개','4개'],[
        [tag(i)]+[pct(n,328)+f'<small>{n}회</small>' for n in model[i]['overall']['stages']] for i in ids])
def stability(ids):
    out=[]
    for i in ids:
        t=model[i]['tie']
        if t:out.append([tag(i),f"{t['low']}~{t['high']}회",t['over'],t['goal'],t['all'],t.get('strict','—')])
    return table(['방법','328회 중 적중','55% 초과','상승도 충족','세 기간 55% 초과¹','86회씩도 상승¹'],out)
def simulated():
    first=list(rows('null.csv'));second=list(rows('reselected.csv'))
    matrix=[];out={}
    for tag0,label0,tests in [('fixed','두 기준 고정',first),('new','기준 재선별',second)]:
        assert len(tests)>0 and [e['trial'] for e in tests]==list(range(len(tests)))
        assert all(0<=e['peakAll']<=e['peakRising']<=e['peak']<=328 and e['seconds']>0 for e in tests)
        v=[sum(e[f]>=cut for e in tests) for f,cut in [('peak',181),('peakRising',181),('peakRising',184),('peakAll',184)]]
        out[tag0]=dict(n=len(tests),over55=v[0],rising=v[1],rising184=v[2],all184=v[3],seconds=sum(e['seconds'] for e in tests))
        print(tag0,out[tag0])
        matrix.append([label0,len(tests)]+[f'{n}건<small>{pct(n,len(tests))}</small>' for n in v])
    return out,table(['가상 기록','이력 수','55% 초과','상승도 충족','상승 및 184회 이상','세 기간도 55% 초과²'],matrix)
def comparisons():
    namesOff=['초반 점수를 끝까지 사용','6개에서 변경','합의 가점 없음','중간 복구 없음','실적 보정 없음','직전 숫자 항상 제외','실적 보정 없음']
    return table(['방식','비교 조건','최종 숫자 변경','새 적중','놓친 적중','순증'],[
        [tag(i),namesOff[j],e['changed4'],e['gained'],e['lost'],f"{e['gained']-e['lost']:+d}"] for j,i in enumerate(active) for e in [effect[i]]])
def locktab():
    body=[]
    for f,i in enumerate(locked,1):
        a=D['lockedIntervals'][f'{f}/{A}'];b=D['lockedIntervals'][f'{f}/{B}']
        def delta(x):return f"{x['delta']:+.2f}<small>{x['adjusted'][0]:+.2f} ~ {x['adjusted'][1]:+.2f}</small>"
        body.append([tag(i),model[i]['train'],stat(i,'late'),ordered(model[i]['latter']),delta(a),delta(b)])
    return table(['156회에 고정','139회 적중','이후 189회','63회씩 적중 수','A 대비 %p','B 대비 %p'],body)
def focus():
    data=defaultdict(dict)
    for row in rows('focus.csv'):
        k,r,n=row['id'],row['round'],row['span']
        assert r not in data[k,n]
        data[k,n][r]=row
    viz=[];off={}
    for n in sorted(n for i,n in data if i==peak):
        block=data[peak,n];assert sorted(block)==list(range(2,346))
        y=C['rounds']
        def total(field,lo=18,hi=345):return sum(block[r][field]>>y[r]&1 for r in range(lo,hi+1))
        if n==24:
            assert all(block[r]['weighted']==C['sets'][str(peak)][r-2][-1] for r in range(2,346))
            assert total('weighted')==186 and total('fixed')==179
            for name,k in [('gained',1),('lost',-1)]:
                off[name]=[r for r in range(18,346) if ((block[r]['weighted']>>y[r])&1)-((block[r]['fixed']>>y[r])&1)==k]
            assert len(off['gained'])==8 and len(off['lost'])==1
        p=total('weighted')
        viz.append([f'{n}회',p,pct(p,328),ordered([total('weighted',r,r+81) for r in [18,100,182,264]]),ordered([total('weighted',r,r+62) for r in [157,220,283]])])
    text=table(['최근 실적 반영','328회 적중','최종 적중률','82회씩 적중 수','63회씩 적중 수'],viz)
    text+='<p>24회 실적 반영으로 새로 맞힌 회차는 '+', '.join(str(v) for v in off['gained'])+'회다. 놓친 회차는 '+str(off['lost'][0])+'회다.</p>'
    print("Focus",off)
    return text
def form(i):
    if i in (A,B):return '이전 실험의 압축 순서와 일치한다.'
    p=settings[i]
    if i>=78000000:
        return f"앞 단계 A 비중 {p['front']/32*100:g}%, {p['cut']}개를 남긴 뒤 {p['back']/32*100:g}%. 최근 {p['window']}회의 단계별 실적에 따라 보정한다."
    msg=names[p['family']-1]+' · '
    if p['family'] in [1,2,7]:msg+=f"{p['switchAt']}개를 남긴 뒤 A 비중을 {100*p['leadWeight']/32:g}%에서 {100*p['tailWeight']/32:g}%로 바꾼다. "
    if p['family'] in [5,7]:
        unit=['최종','단계별','여러 단계의 평균','최근 절반을 두 배로 본 최종'][p['metric']]
        msg+=f"최근 {p['window']}회의 {unit} 적중 수 차이를 반영한다."
    if p['family']==3:msg+=f"두 기준의 {p['consensusN']}개 후보에 모두 있으면 가점을 준다."
    if p['family']==4:msg+=f"{p['restoreN']}개로 줄일 때 반대 방식의 상위 후보 한 개가 돌아올 수 있다."
    if p['family']==6:msg+=f"최근 {p['window']}회 중 직전 숫자가 반복된 비율이 {p['threshold']}% 이상이면 첫 탈락에서 직전 숫자를 보호한다."
    return msg
def options():
    opts='';seen=set()
    for name,ids in [('핵심 비교',[peak,primary,SIX,OFF,A,B,group,77125243]),('효과가 있었던 방식별 후보',active),
                     ('156회까지 고정한 후보',locked),('추가 조건 충족',X['passed']),('기본 조건 충족',D['qualifying']),('나머지 비교',list(model))]:
        items=''
        for i in ids:
            if i in seen:continue
            items+=f'<option value="{i}">{i} · {label(i)}</option>';seen.add(i)
        if items:opts+=f'<optgroup label="{name}">'+items+'</optgroup>'
    return opts
def actual():
    return table(['계열','설정 수','서로 다른 경로','최종 55% 초과','상승도 충족','2회부터도 55% 초과','최다 적중'],[
        [names[j-1]]+[f"{e[key]:,}" for key in ('tried','uniquePaths','over55','goal','all55','high')] for j,e in families.items()])
def scriptData():
    return json.dumps(dict(rounds=C['rounds'],sets=C['sets'],desc={i:form(i) for i in model}),separators=(',',':'),ensure_ascii=False)
def publish():
    calibration,ct=simulated()
    insert=dict(CONTEXT=scriptData(),OPTIONS=options(),STAGES=stages(main),
        TREND=profiles([A,B,primary,SIX,OFF,peak,group,77125243]),
        METHOD=more('직접 교체 등 계열별 첫 설정',profiles(original)+stages(original))+
            more('최종 후보에 차이가 생긴 7개 방식의 추세',profiles(active))+
            more('효과가 없었던 설정도 포함한 7개 계열별 최고 순위',profiles(post)+stages(post))+
            more('기본 탐색에서 두 분할 상승 조건을 충족한 26개',profiles(D['qualifying']))+
            more('추가 탐색에서 세 분할 상승 조건을 충족한 11개',profiles(X['passed'])+stability(X['passed'])),
        EFFECTS=comparisons(),FOCUS=more('최근 분석 기간을 바꾼 결과와 적중이 바뀐 회차',focus()),
        TIES=stability([SIX,OFF,primary,peak,group,77125243]),LOCKED=locktab(),CALIBRATION=ct,COUNTS=actual())
    source=(ROOT/'view.html.in').read_text()
    for field,value in insert.items():
        mark='@@'+field+'@@'
        assert mark in source,field
        source=source.replace(mark,value)
    assert '@@' not in source
    assert source.count('<table>')==source.count('</table>')
    with (ROOT/'results.html').open('x') as f:f.write(source)
    write('calibration.json',calibration)
    with (ROOT/'manifest.sha256').open('x') as out:
        for file in sorted(ROOT.iterdir()):
            if file.is_file() and file.name!='manifest.sha256':
                out.write(digest(file.name)+'  '+file.name+'\n')
    print('Published',len(model),'models and',len(C['rounds'])-2,'rounds')
if __name__=='__main__':publish()
