from analyze import *
from collections import Counter
from html import escape
import math

def to_int(raw):
    return {int(k):v for k,v in raw.items()}

def examine(primary):
    more=[int(s.split()[0]) for s in (HERE/'shortlist.txt').read_text().splitlines() if int(s.split()[0]) not in IDS]
    extra,_=stat.collect('explore',more,20480)
    summary={k:primary[k] for k in IDS}|extra
    assert len(summary)==144
    assert all(x['all']['pairs']==x['all']['n'] for x in summary.values())
    probe={}
    for k,x in summary.items():
        tr=x['trend']
        a=x['all']
        check={f:tr[f]['rising'] for f in ('any','total','sixth','multi')}
        check['both']=check['any'] and check['total']
        check['both_split']=tr['any']['both_halves'] and tr['total']['both_halves']
        for target,name in ((BASE,'base'),(0,'app')):
            ref=primary[target]
            check[name]=a['any']>ref['all']['any']
            check[name+'All']=all(a[f]>=ref['all'][f] for f in ['any','total','sixth','multi']) and check[name]
            check[name+'Late']=x['periods'][-1]['any']>ref['periods'][-1]['any']
        check['improving']=check['both'] and check['baseAll'] and check['appAll']
        probe[k]=check
    counts={f:sum(x[f] for x in probe.values()) for f in next(iter(probe.values()))}
    save('breadth.json',dict(counts=counts,flags=probe,summary={k:{f:x[f] for f in ['all','periods','trend']} for k,x in summary.items()}))
    print('coverage',counts)
    return counts,summary

def pct(x,f='any'):
    return f"{100*x[f]/x['n']:.2f}%"
def per(x,f='total'):
    return f"{1000*x[f]/x['n']:.2f}"
def label(k):
    return {0:'현재 앱',BASE:'3019875',-1:'한 쌍 무작위',-34:'③ + ④',-36:'③ + ⑥'}.get(k,str(k))
def name(k):
    if k in LOCK: return PLAN['policies'][LOCK[k]-1]
    if k>34600000: return PLAN['policies'][(k-34600001)%6]
    return {0:'55837 + 교체',BASE:'기준 · 유사 구간',-1:'대조군',-34:'적중 가중치만',-36:'최근 경쟁만'}[k]
def title(k):
    return f'<b>{label(k)}</b><small>{name(k)}</small>'
def table(cols,rows):
    line=lambda row,tag: '<tr>'+''.join(f'<{tag}>{v}</{tag}>' for v in row)+'</tr>'
    return '<div class="scroll"><table><thead>'+line(cols,'th')+'</thead><tbody>'+''.join(line(r,'td') for r in rows)+'</tbody></table></div>'
def rates(data,keys):
    rows=[]
    for k in keys:
        a=data[k]['all']
        rows.append([title(k),pct(a),per(a),per(a,'seventh'),per(a,'sixth'),pct(a,'multi'),f"{a['first']}건",f"{data[k]['firstDraws']}회"])
    return table(['방식','1세트 이상','당첨 세트¹','7등만¹','6등 이상¹','2세트 동시','1등 원건수','1등 해당 회차'],rows)
def raw(data,keys):
    fields=['n','any','total','seventh','sixth','first','multi']
    return table(['방식','묶음 수','당첨 묶음','당첨 세트','7등만','6등 이상','1등','2세트 동시'],[[label(k)]+[f"{data[k]['all'][f]:,}" for f in fields] for k in keys])
def periods(data,keys):
    rows=[]
    for k in keys:
        parts=data[k]['periods']
        diff=100*(parts[2]['any']/parts[2]['n']-parts[0]['any']/parts[0]['n'])
        rows.append([label(k)]+[pct(p)+f'<small>{per(p)}세트</small>' for p in parts]+[f'{diff:+.2f}%p','예' if all(data[k]['trend'][f]['rising'] for f in ('any','total')) else '아니요'])
    return table(['방식','157~219회','220~282회','283~345회','후기 − 초기','둘 다 연속 상승'],rows)

def chart(data,keys):
    x=[76,300,524]
    def y(a):return 235-(100*a['any']/a['n']-28)*34
    svg='<svg viewBox="0 0 600 280" role="img" aria-label="같은 63회씩 세 구간에서 한 세트 이상 당첨된 비율의 변화">'
    for n in range(28,35):
        h=235-(n-28)*34
        svg+=f'<path d="M45 {h} H566" stroke="#dae4e6"/><text x="6" y="{h+4}">{n}%</text>'
    note=''
    for i,k in enumerate(keys):
        color=['#30567e','#008365','#bd5325'][i]
        p=list(zip(x,[y(v) for v in data[k]['periods']]))
        assert all(0<=b<250 for _,b in p)
        points=' '.join(f'{a},{b:.1f}' for a,b in p)
        svg+=f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="{["none","10 3","3 2"][i]}"/>'
        for a,b in p:svg+=f'<circle cx="{a}" cy="{b}" r="4" stroke="white" fill="{color}"/>'
        note+=f'<b style="color:{color}">{label(k)}</b>　'
    for a,t in zip(x,['157~219회','220~282회','283~345회']):
        svg+=f'<text text-anchor="middle" x="{a}" y="262">{t}</text>'
    return '<figure>'+note+svg+'</svg></figure>'

def interval_table(ci):
    rows=[]
    for k in [BASE]+IDS:
        for ref in (0,BASE,-1,'trend'):
            if ref==k:continue
            d=ci[f'{k}/{ref}/any']
            show=lambda z:f'{z[0]/10:+.2f} ~ {z[1]/10:+.2f}'
            rows.append([label(k),label(ref) if ref!='trend' else '후기 − 초기',f"{d['delta']/10:+.2f}",show(d['ci95']),show(d['adjusted'])])
    return table(['방식','비교 기준','차이 (%p)','95% 구간','보정 구간'],rows)
def details(t,s):
    return f'<details><summary>{t}</summary>{s}</details>'
def trade_table(data):
    out=[]
    for k in IDS:
        a=data[k]
        t=a['switches']
        out.append([label(k),f"{100*t[4]/a['all']['n']:.1f}%",f"{t[5]:,}",f"{t[6]:,}",f"{t[5]-t[6]:+,}",f"{t[7]-t[8]:+,}",f"{a['keptBase']} / {data[BASE]['all']['first']}"])
    return table(['방식','발급 변경','새 당첨','놓친 당첨','순증 묶음','6등 이상 순증','기준 1등 유지'],out)
def events(data,keys):
    out=[]
    for k in keys:
        c=Counter((e['round'],e['group'],e['number']) for e in data[k]['firstEvents'])
        for (r,g,n),times in sorted(c.items()):out.append([label(k),f'{r}회',f'{g}조 {n}',times])
    return table(['방식','회차','일반 1등 번호','일치한 시드 수'],out)
def one_draw(data,keys):
    out=[]
    for k in keys:
        a=data[k]['last']
        out.append([label(k),pct(a),per(a),per(a,'seventh'),per(a,'sixth'),pct(a,'multi'),a['first']])
    return table(['방식','1세트 이상','당첨 세트¹','7등만¹','6등 이상¹','2세트 동시','1등 건수'],out)

def split_table(data,keys):
    rows=[]
    for k in keys:
        for i,period in enumerate(data[k]['halves']):
            rows.append([label(k),'AB'[i]]+[pct(p) for p in period]+[per(p) for p in period])
    return table(['방식','시드','초기','중기','후기','초기 세트¹','중기 세트¹','후기 세트¹'],rows)
