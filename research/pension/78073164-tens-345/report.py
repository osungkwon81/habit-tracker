from measure import *
D=read('measured.json')
m={int(k):e for k,e in D['models'].items()}
names=read('plan.json')['groups']
focus=D['focus'];locks=D['locked']
def pct(a,b):return f"{100*a/b:.2f}%"
def title(i):
    x=m[i]['setting']
    return f"<b>{i}</b><small>{names[x['group']]} · {x['window']}회</small>"
def flow(v):
    s=' → '.join(map(str,v))
    return f'<strong>{s}</strong>' if rising(v) else s
def table(head,body):
    row=lambda r,k:'<tr>'+''.join(f'<{k}>{v}</{k}>' for v in r)+'</tr>'
    return '<div class="wrap"><table><thead>'+row(head,'th')+'</thead><tbody>'+''.join(row(r,'td') for r in body)+'</tbody></table></div>'
def fold(a,b):return '<details><summary>'+a+'</summary>'+b+'</details>'
def stats(group):
    return table(['방법','7등만','6등 이상','6등 이상 비율','82회씩','63회씩','86회씩','2회부터'],[
        [title(i),186-x['all'],x['all'],pct(x['all'],328),*[flow(v) for v in splits(x)],x['full']] for i in group for x in [m[i]['setting']]])
def stable(group):
    return table(['방법','동점 변경 적중 범위','중앙값','세 분할 상승','기간 변경 적중 범위','세 분할 상승'],[
        [title(i),f"{t['lo']}~{t['hi']}회",t['mid'],str(t['goal'])+' / 256',f"{nb['lo']}~{nb['hi']}회" if nb else '—',str(nb['goal'])+' / 80' if nb else '—'] for i in group for t,nb in [(m[i]['tie'],m[i]['neighbors'])]])
def settings(i):
    s=m[i]['setting']
    one=names[s['group']]+' '+str(s['window'])+'회'+(' 역순' if s['reverse'] else '')
    two=names[s['other']]+' '+str(s['window2'])+'회'+(' 역순' if s['reverse2'] else '')
    if i>=90000001:return f"{one}로 {s['weight1']}개까지 압축 → {two}로 1개 선택"
    return one if s['weight2']==0 else f"{one}와 {two} 점수 조합 ({s['weight1']}, {s['weight2']})"
def fixed():
    result=[]
    for i in locks:
        e=m[i];v=D['bands'][str(i)]
        result.append([title(i),e['train'],e['late'],flow(splits(e['setting'])[1]),f"{v['delta']:+.2f}",' ~ '.join(f'{x:+.2f}' for x in v['adjusted'])])
    return table(['156회에 고정','이전 139회','이후 189회','이후 63회씩','기준 대비 %p','보정 구간'],result)
def calibrate():
    first=list(rows('null.csv'));second=list(rows('cut-null.csv'))
    for r in (first,second):assert [x['trial'] for x in r]==list(range(len(r)))
    body=[];report={}
    for label,sample,k,target in [('점수 조합 · 세 분할 상승',first,'alt',32),('단계별 압축 · 세 분할 상승',second,'top',37),
        ('단계별 압축 · 세 분할 상승',second,'top',36),('단계별 압축 · 횟수와 전환율 모두 상승',second,'rate',35),
        ('단계별 압축 · 상승 제약 없음',second,'peak',40)]:
        hits=sum(x[k]>=target for x in sample);size=len(sample)
        report[label+' '+str(target)]=[hits,size]
        body.append([label,str(target)+'회 이상',f'{hits} / {size}',pct(hits,size)])
    print(report)
    return report,table(['가상 이력에서 같은 탐색','기준','해당 이력','비율'],body)
def main():
    tests,tbl=calibrate()
    opts=[];seen=set()
    for name,group in [('주요 비교',focus),('156회까지 선별',locks),('점수 조합',sorted(i for i in m if i<90000001)),('단계별 압축',sorted(i for i in m if i>=90000001))]:
        opts.append(f'<optgroup label="{name}">')
        for i in group:
            if i in seen:continue
            seen.add(i);opts.append(f'<option value="{i}">{i} · {names[m[i]["setting"]["group"]]}</option>')
            m[i]['description']=settings(i)
        opts.append('</optgroup>')
    assert len(seen)==len(m)
    payload=json.dumps(dict(models=m,hist=D['hist'],ref=D['ref']),ensure_ascii=False,separators=(',',':'))
    other=[80116047,80114209,80106251]
    values={'OPTIONS':''.join(opts),'DATA':payload,'FOCUS':stats(focus),'STABLE':stable(focus+other),
        'LOCKED':fold('사전에 고정한 16개 방식의 성적과 95% 보정 구간',fixed()),
        'ETC':fold('점수 조합 대표 결과',stats(other))+fold('최종 비교한 66개 방식',stats(sorted(m,key=lambda i:-m[i]['setting']['all']))),
        'RANDOM':tbl}
    html=(root/'template.html.in').read_text()
    for k,v in values.items():
        assert '@@'+k+'@@' in html
        html=html.replace('@@'+k+'@@',v)
    assert '@@' not in html
    with (root/'results.html').open('x') as f:f.write(html)
    save('calibration.json',tests)
    with (root/'manifest.sha256').open('x') as out:
        for f in sorted(root.iterdir()):
            if f.is_file() and f.name!='manifest.sha256':out.write(digest(f.name)+'  '+f.name+'\n')
if __name__=='__main__':main()
