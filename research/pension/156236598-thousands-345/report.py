from measure import *
D=load('measured.json')
models,audit,joint,data=[{int(i):v for i,v in D[k].items()} for k in ['models','audit','joint','data']]
labels=load('plan.json')['groups']
def fmt(x,n):return f'{100*x/n:.2f}%'
def table(header,lines):
    def row(r,tag):return '<tr>'+''.join(f'<{tag}>{x}</{tag}>' for x in r)+'</tr>'
    return '<div class="wrap"><table><thead>'+row(header,'th')+'</thead><tbody>'+''.join(row(r,'td') for r in lines)+'</tbody></table></div>'
def seq(v):
    t=' → '.join(map(str,v))
    return '<strong>'+t+'</strong>' if all(x<y for x,y in zip(v,v[1:])) else t
def desc(i):
    m=models[i]
    a=labels[m['group']]+' '+str(m['window'])+'회'+(' 역순' if m['reverse'] else '')
    b=labels[m['other']]+' '+str(m['window2'])+'회'+(' 역순' if m['reverse2'] else '')
    return a+'로 '+str(m['keep'])+'개 압축 → '+b+'로 1개 선택' if m['keep']<10 else a+'와 '+b+' 점수 조합'
def result(ids):
    return table(['방식','4등 이상','회차 대비','5등만','82회씩','63회씩','86회씩','전환율도 상승'],[
        [i,n,fmt(n,328),13-n,*map(seq,parts(models[i])),'예' if audit[i]['level']==2 else '—'] for i in ids for n in [models[i]['all']]])
def stress():
    return table(['방식','동점 변경','기간 변경','동시 변경','전환율도 상승','적중 범위'],[
        [i,str(a['tieRise'])+' / 256',str(a['winRise'])+' / 80',fmt(j['rising'],20480),fmt(j['conversion'],20480),str(j['min'])+'~'+str(j['max'])+'회'] for i in focus for a,j in [(audit[i],joint[i])]])
def confidence(v):return ' ~ '.join(f'{p*100:.1f}%' for p in v)
def frozen():
    return table(['방식','초반 3회 중','후반 10회 중','후반 63회씩','전환율 95% 구간','32개 보정 구간'],[
        [i,s['train'],s['late'],seq(parts(s)[1]),*map(confidence,s['bands'])] for i in D['old'] for s in [models[i]]])
def nulls():
    sample=list(rows('null.csv'));n=len(sample)
    assert n and all(v['trial']==i for i,v in enumerate(sample))
    out=[];report={}
    for label,key,k in [('점수 조합 · 횟수 상승','blendUp',7),('압축 · 상승 조건 없음','stage',10),('압축 · 횟수 상승','stageUp',10),('압축 · 횟수와 전환율 상승','stageRate',9)]:
        a=sum(v[key]>=k for v in sample);report[label]=[a,n]
        out.append([label,str(k)+'회 이상',str(a)+' / '+str(n),fmt(a,n)])
    print(report);write('calibration.json',report)
    return table(['같은 조건을 만족하는 방식이 한 개 이상','적중 기준','가상 이력','비율'],out)
def build():
    ref='../78073164-tens-345/template.html.in'
    style=Path(ref).read_text().split('<style>')[1].split('</style>')[0]
    opts=''.join(f'<option value="{i}">{i} · '+labels[models[i]['group']]+'</option>' for i in focus)
    for i,e in data.items():e['desc']=desc(i)
    payload=json.dumps(dict(data=data,actual=D['actual'],levels=D['levels'],opp=D['opportunities']),ensure_ascii=False,separators=(',',':'))
    html=Path('template.html.in').read_text()
    for k,v in dict(STYLE=style,FOCUS=result(focus),STRESS=stress(),FROZEN=frozen(),OPTIONS=opts,DATA=payload,ALL=result(sorted(joint,key=lambda i:(-models[i]['all'],i))),NULL=nulls()).items():
        assert '@@'+k+'@@' in html
        html=html.replace('@@'+k+'@@',v)
    assert '@@' not in html
    with open('results.html','x') as f:f.write(html)
    files=[str(p) for p in sorted(Path('.').iterdir()) if p.is_file() and p.name!='manifest.sha256']
    files+=[ref,'../unified-500-345/history.txt','../ending-only-345/trend-paths.csv','../ending-blends-345/extra-paths.csv','../78073164-tens-345/suffixes.csv','../90621369-hundreds-345/forward.csv']
    for folder,names in [('ending-only-345','EndingSignals EndingLab Trend TrendReplay'),('ending-blends-345','Inputs Fine Trial Blend'),('78073164-tens-345','Tens Cut Run'),('90621369-hundreds-345','Fixed Features Explore Replay')]:
        files+=['../'+folder+'/'+n+'.java' for n in names.split()]
    with open('manifest.sha256','x') as out:
        for path in files:out.write(digest(path)+'  '+path+'\n')
if __name__=='__main__':build()
