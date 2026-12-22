from measure import *
d=read('measured.json')
m={int(k):e for k,e in d['models'].items()}
names=read('plan.json')['groups']
names.append("이전 성적에 따라 변경")
def title(i):
    s=m[i]['cfg']
    if i>=170000001:return str(i)+'<small>'+online(s)+'</small>'
    return str(i)+'<small>'+names[s['group']]+' · '+str(s['window'])+'회</small>'
def online(s):
    return ('전체' if s['window']==345 else str(s['window'])+'회')+' · '+['백의 자리','7등 이상 중 백의 자리','6등 이상 중 백의 자리'][s['mode']]
def description(i):
    s=m[i]['cfg']
    if i>=170000001:return online(s)+' 적중 횟수로 매회 3,072개 규칙 중 하나를 선택'
    a=names[s['group']]+' '+str(s['window'])+'회'+(' 역순' if s['reverse'] else '')
    b=names[s['other']]+' '+str(s['window2'])+'회'+(' 역순' if s['reverse2'] else '')
    if s['keep']<10:return a+'로 '+str(s['keep'])+'개 압축 → '+b+'로 1개 선택'
    return a if s['w2']==0 else a+'와 '+b+' 점수 조합 ('+str(s['w1'])+', '+str(s['w2'])+')'
def table(head,body):
    row=lambda a,k:'<tr>'+''.join(f'<{k}>{b}</{k}>' for b in a)+'</tr>'
    return '<div class="wrap"><table><thead>'+row(head,'th')+'</thead><tbody>'+''.join(row(r,'td') for r in body)+'</tbody></table></div>'
def trend(x):
    line=' → '.join(map(str,x))
    return '<strong>'+line+'</strong>' if all(a<b for a,b in zip(x,x[1:])) else line
def percent(k,n):return f'{k*100/n:.2f}%'
def stats(group):
    return table(['방식','5등 이상','회차 대비','6등만','82회씩','63회씩','86회씩','최근 52회','최근 16회'],[
        [title(i),k,percent(k,328),36-k,*map(trend,parts(s)),m[i]['last52'],m[i]['last16']] for i in group for s in [m[i]['cfg']] for k in [s['all']]])
def span(a,b):return str(a) if a==b else str(a)+'~'+str(b)
def stability():
    return table(['방식','동점 변경 256개','횟수 상승','비율도 상승','기간 변경 80개','횟수 상승','비율도 상승'],[
        [title(i),span(*t[2:])+'회',t[0],t[1],span(*w[2:])+'회',w[0],w[1]] for i in focus[:5] for t,w in [(m[i]['ties'],m[i]['windows'])]])
def ci(v):return ' ~ '.join(f'{100*b:.1f}%' for b in v)
def frozen():
    return table(['156회에 고정','이전 139회','이후 189회','후반 63회씩','전환율','95% 구간','24개 보정 구간'],[
        [title(int(i)),n,e['late'],trend(parts(e['cfg'])[1]),percent(e['late'],27),*map(ci,e['ci'])] for i,n in d['locked'].items() for e in [m[int(i)]]])
def nulls():
    tests={};body=[]
    for f,cond,threshold,key in [
        ('blend','점수 조합 · 횟수 상승',12,'rising'),
        ('filter','압축 · 횟수 상승',15,'rising'),
        ('filter','압축 · 횟수와 전환율 상승',15,'conversion'),
        ('filter','압축 · 상승 조건 없음',16,'peak'),
        ('stability','압축 · 전환율까지 상승 + 동점 256개와 기간 40개 이상 유지',13,'half'),
        ('stability','압축 · 전환율까지 상승 + 동점 256개와 기간 80개 모두 유지',13,'all')]:
        sample=list(rows(f+'-null.csv'));n=len(sample)
        assert n>0 and all(v['trial']==j for j,v in enumerate(sample))
        if f=='stability':assert n==128
        k=sum(v[key]>=(1 if f=='stability' else threshold) for v in sample)
        tests[cond]=[k,n]
        body.append([cond,str(threshold)+'회 이상',f'{k} / {n}',percent(k,n)])
    print(tests);save('calibration.json',tests)
    return table(['같은 탐색에서 조건을 충족한 방식이 하나 이상','기준','해당 이력','비율'],body)
def build():
    opts=[];seen=set();models={}
    for label,group in [('주요 비교',focus),('매회 변경',range(170000001,170000010)),('156회 고정',list(map(int,d['locked']))),('단계별 압축',sorted(i for i in m if i>=120000001)),('점수 조합',sorted(m))]:
        opts.append('<optgroup label="'+label+'">')
        for i in group:
            if i in seen:continue
            seen.add(i);e=m[i]
            opts.append(f'<option value="{i}">{i} · '+names[e['cfg']['group']]+'</option>')
            models[i]=dict(paths=e['paths'],hits=e['hits'],kept=e['kept'],desc=description(i))
        opts.append('</optgroup>')
    assert len(seen)==109
    source='../78073164-tens-345/template.html.in'
    style=Path(source).read_text().split('<style>')[1].split('</style>')[0]
    payload=json.dumps(dict(models=models,hist=d['hist'],seven=d['seven'],six=d['six']),ensure_ascii=False,separators=(',',':'))
    html=Path('template.html.in').read_text()
    for k,v in dict(STYLE=style,OPTIONS=''.join(opts),DATA=payload,FOCUS=stats(focus),STABLE=stability(),FROZEN=frozen(),ONLINE=stats(range(170000001,170000010)),RANDOM=nulls(),ALL=stats(sorted(m,key=lambda i:-m[i]['cfg']['all']))).items():
        assert '@@'+k+'@@' in html
        html=html.replace('@@'+k+'@@',v)
    assert '@@' not in html
    with open('results.html','x') as out:out.write(html)
    files=[str(p) for p in sorted(Path('.').iterdir()) if p.is_file() and p.name!='manifest.sha256']
    files+=[source,'../unified-500-345/history.txt','../78073164-tens-345/suffixes.csv','../ending-blends-345/extra-paths.csv','../ending-only-345/trend-paths.csv']
    for folder,names_ in [('ending-only-345','EndingSignals EndingLab Trend TrendReplay'),('ending-blends-345','Inputs Fine Trial Blend'),('78073164-tens-345','Tens Cut Run')]:
        files+=['../'+folder+'/'+x+'.java' for x in names_.split()]
    with open('manifest.sha256','x') as out:
        for f in files:out.write(digest(f)+'  '+f+'\n')
if __name__=='__main__':build()
