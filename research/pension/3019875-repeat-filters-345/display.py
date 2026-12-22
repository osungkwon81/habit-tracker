from counts import *
from html import escape
from collections import defaultdict

style="""*{box-sizing:border-box}body{background:#f8faf9;color:#19323d;font:15px/1.65 -apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;word-break:keep-all;margin:0}
main{max-width:1120px;padding:34px 32px 70px;margin:auto}header{border-top:4px solid #0d796b;padding-top:16px}header b,strong,a{color:#006c5a}h1{line-height:1.32;letter-spacing:-.045em;margin:10px 0 16px;font-size:clamp(25px,4vw,35px)}h2{margin:34px 0 8px;letter-spacing:-.035em;font-size:21px}h3{font-size:16px}
p{margin:8px 0 14px;color:#38525b}small{display:block;color:#536c77;font-size:12px}aside{padding:14px 20px;border-left:4px solid #00816a;background:#e4f3ef;margin-bottom:16px}
.scroll{overflow:auto;margin:12px 0 18px;border-radius:8px;border:1px solid #dce5e5}
table{font-size:14px;font-variant-numeric:tabular-nums;border-spacing:0;width:100%;background:white;white-space:nowrap}
td,th{text-align:right;padding:10px 12px;border-bottom:1px solid #e6eded}th{font-size:13px;background:#e9f1ef;color:#234d49}
td:first-child,th:first-child{position:sticky;left:0;text-align:left;background:white}th:first-child{background:#e9f1ef}
tr:last-child td{border:0}tbody tr:hover td{background:#eff9f7}summary{color:#165b55;cursor:pointer;font-weight:600}details{border-bottom:1px solid #d2dfdf;padding:12px 0}svg{display:block;width:100%;max-width:660px;margin:auto;font-size:13px;fill:#3e515a}figure{margin:12px auto;text-align:center}.tiny{font-size:13px}
@media(max-width:700px){main{padding:20px 13px 45px}td,th{padding:8px 9px;font-size:13px}}@media print{body{background:white}main{padding:0}.scroll{overflow:visible}table,th,td{font-size:10px;padding:5px}}"""

def html(name,title,strap,body):
    with (ROOT/name).open('x',encoding='utf-8') as f:
        f.write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{style}</style><main><header><b>{strap}</b><h1>{title}</h1></header>{body}</main></html>')

def table(head,rows):
    cell=lambda row,tag:'<tr>'+''.join(f'<{tag}>{v}</{tag}>' for v in row)+'</tr>'
    return '<div class="scroll"><table><thead>'+cell(head,'th')+'</thead><tbody>'+''.join(cell(row,'td') for row in rows)+'</tbody></table></div>'
def more(label,body):
    return f'<details><summary>{label}</summary>{body}</details>'
def pct(d,key='any'):
    return f"{rate(d,key)/10:.3f}%"
def num(d,key='total'):
    return f"{rate(d,key):.3f}"
def label(i):
    return ['3019875 원본','① 3회 이상 반복 제외','② ①에서 3쌍도 제외','③ 1쌍·2쌍만 허용','무작위 대조군'][i]
def rates(records,ids,fmt=label):
    rows=[]
    for i in ids:
        e=records[i]
        d=e['all']
        rows.append([fmt(i),pct(d),num(d),num(d,'seventh'),num(d,'sixth'),pct(d,'multi'),f"{d['first']:,}건",f"{e['firstRounds']}회"])
    return table(['방법','1세트 이상','7등 이상¹','7등만¹','6등 이상¹','2세트 동시','1등 일치','1등 회차'],rows)
def raw(records,ids,fmt=label):
    return table(['방법','당첨 묶음','당첨 세트','7등만','6등 이상','1등','2세트 동시','총 묶음'],[
        [fmt(i)]+[f"{records[i]['all'][k]:,}" for k in ['any','total','seventh','sixth','first','multi','n']] for i in ids])
def periods(parts,ids,fmt=label):
    rows=[]
    for i in ids:
        vals=[p[i]['all'] for p in parts]
        rows.append([fmt(i)]+[pct(row)+f'<small>{num(row)}세트</small>' for row in vals]+
                    ['예' if all(rate(vals[0],f)<rate(vals[1],f)<rate(vals[2],f) for f in ['any','total']) else '아니요'])
    return table(['방법','157~219회','220~282회','283~345회','두 지표 모두 연속 증가'],rows)
def first_table(records,ids,fmt=label):
    out=[]
    for i in ids:
        r=records[i]
        counts=Counter((e['round'],e['group'],e['number']) for e in r['firstEvents'])
        for (draw,g,n),cnt in sorted(counts.items()):out.append([fmt(i),draw,f'{g}조 {n}',cnt])
    return table(['방법','회차','일반 1등 번호','시드 수'],out)
def uncertainty(ci,ids,fmt=label):
    rows=[]
    for key,description in [('any','당첨 묶음'),('total','당첨 세트'),('sixth','6등 이상'),('multi','2세트 동시'),('seventh','7등만')]:
        for i in ids:
            for control in [0,4]:
                k=f'{i}/{control}/{key}'
                if k not in ci:continue
                x=ci[k]
                interval=lambda a:f'{a[0]:+.3f} ~ {a[1]:+.3f}'
                rows.append([fmt(i),description,label(control),f"{x['delta']:+.3f}",interval(x['ci95']),interval(x['adjusted'])])
    return table(['방법','측정 항목','비교 기준','차이','95% 구간','다중 비교 보정'],rows)

units="""<p class="tiny">¹ 네 세트씩 1,000번 발급했을 때의 당첨 세트 수다. ‘7등만’에 ‘6등 이상’을 더하면 ‘7등 이상’이 된다. 1등은 6등 이상에 포함된다. 2세트 동시 당첨은 1세트 이상 당첨에 포함된다. 반올림으로 합계가 조금 다를 수 있다.</p>
<p class="tiny">일반 당첨번호 기준으로 끝 한 자리만 같으면 7등, 끝 두 자리 이상 같으면 6등 이상이다. 세트마다 같은 여섯 자리를 1~5조로 산다고 가정했다. 1등은 여섯 자리 일치 건수이며 ‘1등 회차’는 같은 추첨을 한 번만 센 수다. 보너스는 제외했다.</p>"""
if __name__=='__main__':
    data=read('filters.json')
    p=data['primary'];full=data['full']
    sets=range(5)
    first=table(['방법','유지','잃은 일치','그중 필터로 불가','새 일치','합계','원천 제외 회차'],[
        [label(i),p[i]['firstKept'],p[i]['firstLost'],p[i]['firstForbidden'],p[i]['firstGained'],p[i]['all']['first'],len(p[i]['forbiddenDraws'])] for i in range(4)])
    shifts=table(['방법','당첨 묶음 순증','당첨 세트 순증','7등만 순증','6등 이상 순증','동시 당첨 순증'],[
        [label(i)]+[f"{p[i]['all'][key]-p[0]['all'][key]:+,}" for key in ['any','total','seventh','sixth','multi']] for i in [1,2,3]])
    panels=table(['방법','A 당첨률','B 당첨률','A 당첨 세트¹','B 당첨 세트¹','A 1등','B 1등'],[
        [label(i),pct(p[i]['A']),pct(p[i]['B']),num(p[i]['A']),num(p[i]['B']),p[i]['A']['first'],p[i]['B']['first']] for i in sets])
    types=table(['방법','중복 없음','1쌍','2쌍','3쌍','한 숫자 3회 이상'],[
        [label(i)]+[f"{100*p[i]['all'][k]/(p[i]['all']['n']*4):.2f}%" for k in ['unique','pair1','pair2','pair3','triple']] for i in range(4)])
    html('filters.html','같은 숫자를 제한하면 당첨이 늘었을까?','연금복권 720+　·　3019875번과 반복 숫자 필터',f"""
    <aside><b>세 필터 모두 당첨 묶음과 당첨 세트가 줄었다.</b> 157~345회에서는 6등 이상만 조금 늘었고, 18~345회로 넓히면 이 증가도 사라졌다. 새로운 제외 규칙을 적용할 근거가 약하다.</aside>
    <p>①은 777123처럼 한 숫자가 세 번 이상 나오는 번호를 제외한다. ②는 ①에서 771122처럼 세 쌍인 번호까지 뺀다. ③은 ②에서 123456처럼 중복이 없는 번호까지 제외한다. 0으로 시작해도 여섯 자리 전부 센다.</p>
    <h2>157~345회 · 이전 실험과 같은 범위</h2>
    <p>189개 추첨에 시드 45,056개를 사용해 방식마다 8,515,584묶음을 발급했다. 원본의 발급 순서 지문과 회차별 당첨 수, 1등이 나온 회차·시드·순서가 전날 기록과 모두 일치했다.</p>
    {rates(p,sets)}{units}
    <h2>원본보다 얼마나 달라졌나</h2>{shifts}
    {more('환산 전 전체 건수',raw(p,sets))}{more('두 시드 그룹의 결과',panels)}
    {more('실제로 나온 반복 형태',types)}{more('63회씩 나눈 당첨률과 1,000묶음당 당첨 세트 수',periods(data['periods'],sets))}
    <h2>1등 일치가 늘어난 이유</h2>
    <p>②는 원본의 38건 중 29건을 유지하고 13건을 새로 맞혔다. 원본에서 놓친 9건 중 4건은 해당 당첨번호 자체가 필터에 걸렸다. 나머지는 앞선 후보를 다시 뽑는 과정에서 난수 순서가 달라져 놓쳤다. 일치한 추첨은 원본과 같은 29회였다.</p>
    {first}<p class="tiny">‘원천 제외 회차’는 해당 회차의 일반 1등 번호가 조건상 나올 수 없었던 추첨 수다. 1등 유지 여부는 동일 회차와 동일 시드로 비교했다.</p>
    {more('회차별 1등 일치 내역',first_table(p,range(4)))}
    <h2>18~345회 · 앱에서 생성 가능한 전체 구간</h2>
    <p>첫 17회는 초기 분석 이력이다. 이후 328개 추첨을 방식별로 14,778,368묶음씩 비교했다. 이 구간에는 위 189회가 포함된다.</p>
    {rates(full,sets)}{more('전체 구간의 원건수',raw(full,sets))}
    <h2>비교 조건과 한계</h2>
    <p>매 회차 직전까지의 이력만 사용했다. 두 번째와 세 번째 세트의 끝 한 자리를 같게 하고, 네 번호의 끝 두 자리를 다르게 했다. 이웃 번호는 최소 세 자리가 다르다. 필터에 걸리면 해당 번호를 다시 뽑아 네 세트를 채웠다. 개인이 당시에 저장해 둔 번호 목록은 추정하지 않았다.</p>
    <p>당첨률은 과거 자료를 반복 생성한 결과다. 모든 필터의 당첨 묶음·세트 수 차이의 95% 구간에 0이 포함됐다. 같은 추첨을 수만 번 반복해도 독립 추첨 수는 늘지 않는다.</p>
    {more('원본·무작위 대비 1,000묶음당 차이와 불확실성','<p>157~345회에서 회차별로 차이를 계산하고 9회 연속 블록을 원형으로 10만 번 재표집했다. 30개 비교에 Bonferroni 보정을 적용했다.</p>'+uncertainty(data['uncertainty'],[1,2,3]))}""")
