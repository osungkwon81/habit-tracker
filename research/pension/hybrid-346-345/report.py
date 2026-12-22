from output import *

data=stat.read('primary.json')
primary=to_int(data['primary'])
old=to_int(data['old'])
factors=to_int(data['factors'])
ci=data['interval']
check,_=load_panel('repeat-{}',24576)
coverage,more=examine(primary)
leader=IDS[0]
best=max(IDS,key=lambda k:primary[k]['all']['any'])
assert leader==34838362 and best==35590041
layout=[0,BASE,*IDS,-1]
factor_order=[BASE,-34,-36,leader]
factor_data=primary|factors
seen=0
for k in layout:
    a,b=primary[k]['all'],check[k]['all']
    print(k,'repeat',pct(b),per(b),per(b,'seventh'),per(b,'sixth'),pct(b,'multi'),b['first'],check[k]['keptBase'],[pct(x) for x in check[k]['periods']])
    seen+=int(k in IDS and b['any']>check[BASE]['all']['any'])
print('repeat above base',seen)
counts=table(['범위','당첨 묶음 증가','당첨 세트 증가','둘 다 증가','두 시드 그룹 모두 재현'],[
    ['확정 6개']+[sum(all(primary[k]['trend'][f][cond] for f in fs) for k in IDS) for fs,cond in [(('any',),'rising'),(('total',),'rising'),(('any','total'),'rising'),(('any','total'),'both_halves')]],
    ['탐색 포함 144개']+[coverage[f] for f in ['any','total','both','both_split']]])
summary=table(['방식','1차 당첨률','2차 당첨률','1차 당첨 세트¹','2차 당첨 세트¹','2차 1등 건수'],[
    [title(k),pct(primary[k]['all']),pct(check[k]['all']),per(primary[k]['all']),per(check[k]['all']),check[k]['all']['first']] for k in layout])
ranking=sorted(more,key=lambda k:(LOCK.get(k,7),k))
config=table(['번호','선택 규칙','최근 경쟁 기간','가중치 기간','적중 반영 계수'],[
    [line.split()[0],name(int(line.split()[0])),line.split()[6]+'회',line.split()[7]+'회',line.split()[8]] for line in (HERE/'locked.txt').read_text().splitlines()])
notes='''<p>¹ 당첨 세트, 7등만, 6등 이상은 <b>4세트씩 1,000번</b> 발급했을 때의 평균 세트 수다. 7등만과 6등 이상을 더하면 당첨 세트 수가 된다. 반올림으로 마지막 자리는 다를 수 있다.</p>
<p>한 세트는 동일한 여섯 자리를 1~5조로 산 것으로 계산했다. 일반 당첨번호의 끝 한 자리만 맞으면 7등, 끝 두 자리 이상이면 6등 이상, 여섯 자리 전체가 맞으면 1등으로 한 번만 센다. 1등은 6등 이상에 포함되며 보너스는 제외한다. 2세트 동시 당첨은 한 세트 이상 당첨된 묶음에 포함된다.</p>'''
styles="""*{box-sizing:border-box}body{margin:0;background:#f5f8f8;color:#172f38;font:15px/1.65 -apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;word-break:keep-all}
main{max-width:1060px;margin:auto;padding:34px 28px 80px}header{border-top:4px solid #007b6a;padding-top:16px}header span{letter-spacing:.04em;color:#036756;font-weight:700}h1{font-size:clamp(25px,4vw,34px);letter-spacing:-.04em;line-height:1.3;margin:8px 0 14px}h2{margin:38px 0 8px;letter-spacing:-.03em;font-size:21px}
p{margin:8px 0 14px;color:#415860}strong{color:#006b5d}.scroll{overflow:auto;margin:12px 0 16px;border:1px solid #d8e4e3;background:white;border-radius:8px}
table{border-collapse:separate;border-spacing:0;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums;font-size:14px}th,td{text-align:right;padding:10px 12px;border-bottom:1px solid #e2eae9}th{color:#23534d;background:#e3f1ed;font-size:13px}tr:last-child td{border:0}td:first-child,th:first-child{position:sticky;left:0;text-align:left;background:#fff}th:first-child{background:#e3f1ed}tbody tr:hover td{background:#eef8f5}small{font-size:12px;color:#567178;display:block}
details{border-bottom:1px solid #d4dfde;padding:10px 0}summary{font-weight:650;cursor:pointer;color:#185d57}figure{margin:14px auto 5px;text-align:center;max-width:650px}svg{width:100%;display:block;font-size:13px;fill:#475e66}.lead{padding:13px 20px;background:#e2f2ec;border-left:4px solid #008365}section{margin:22px 0}.note{font-size:13px}@media(max-width:620px){main{padding:20px 14px}th,td{padding:8px;font-size:13px}figure{font-size:12px}}"""
start='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>연금복권 · 첫 4세트의 당첨 흐름</title><style>'''+styles+'''</style><body><main><header><span>연금복권 720+　·　1~345회 과거 재생</span><h1>첫 4세트 당첨은 꾸준히 늘었을까?</h1></header>'''
html=start+f"""
<div class="lead"><b>확정한 혼합 후보 6개 모두 중반에 하락했고, 후반에도 초기 수준에 미치지 못했다.</b><br>
첫 비교에서 기준 3019875번이 30.88%, 혼합 후보 중 가장 높았던 35590041번이 30.63%, 현재 앱이 30.09%였다. 마지막 63회에는 현재 앱이 이 두 방식보다 높았다.</div>
<p>한 회차에 첫 네 세트를 한 번 발급한 결과를 한 묶음으로 센다. 157~345회 189개 추첨을 20,480개 시드로 반복해 방법별 3,870,720묶음을 비교했다. 여기서 당첨률은 한 세트 이상 맞은 묶음의 비율이다.</p>
<h2>세 구간의 당첨 흐름</h2>
{chart(primary,[0,BASE,best])}
<p>세 구간은 각 63회다. 표 위쪽은 당첨 묶음 비율, 아래쪽은 1,000묶음당 당첨 세트 수다. 그래프의 세로축은 28~34%다.</p>
{periods(primary,layout)}
<h2>7등과 6등 이상, 1등, 두 세트 동시 당첨</h2>
<p>34838362번은 156회까지의 선별 1위다. 35590041번은 이후 구간에서 관찰된 여섯 후보 중 최고값이다.</p>
{rates(primary,layout)}
<div class="note">{notes}</div>
{details('1차 비교의 실제 집계 건수',raw(primary,layout))}
{details('1등에 해당한 추첨 회차와 당첨번호',events(primary,layout))}
{details('345회만 따로 보기 · 4조 408182',one_draw(primary,layout))}
<h2>3019875번에서 다른 전략으로 바꾼 효과</h2>
<p>같은 회차와 시드에서 3019875번이 놓친 당첨을 얻은 경우와, 반대로 당첨을 놓친 경우를 비교했다. 기준 1등 유지는 같은 회차·시드에서 다시 여섯 자리를 맞힌 건수다.</p>
{trade_table(primary)}
{details('선별 1위의 기능별 효과', '<p>34838362번의 네 가지 발급안과 연속 미당첨 감점은 고정했다. ③은 유사 구간, ④는 선택한 전략의 적중 가중치, ⑥은 네 전략의 최근 성적 경쟁이다. 한 번에 한 요소씩 껐다.</p>'+rates(factor_data,factor_order))}
<h2>새 시드에서 같은 결과가 나왔을까?</h2>
<p>2차는 전혀 다른 24,576개 시드로 방법별 4,644,864묶음을 재생했다. 혼합 6개 중 {seen}개가 3019875번의 당첨 묶음 비율을 넘어섰다. 추첨 이력은 두 비교에서 동일하다.</p>
{summary}
{details('2차 비교의 등수와 흐름',rates(check,layout)+periods(check,layout)+trade_table(check))}
{details('1차 시드를 절반씩 나눈 결과',split_table(primary,layout))}
{details('기존 시드 3개 · 567묶음', '<p>현재 앱의 309회 4조 867549는 4번째 세트에 있었다. 기준과 혼합 6개 모두 같은 시드에서 이 번호를 유지하지 못했다.</p>'+raw(old,layout))}
<h2>탐색 범위를 넓힌 결과</h2>
<p>1,244,160개를 생성해 60,428개를 중복으로 제외했다. 발급 순서까지 구분한 1,183,732개 중 방식별 24개를 추렸다. 아래 144개에는 확정한 6개가 포함된다. 증가 여부는 세 구간에서 두 번 연속 높아졌는지로 판단했다.</p>
{counts}
<p>144개 중 전체 당첨 묶음 비율이 현재 앱을 넘은 경우는 {coverage['app']}개, 3019875번을 넘은 경우는 {coverage['base']}개였다. 나머지 138개는 결과를 본 뒤 범위를 넓혀 살펴본 탐색용 비교다.</p>
{details('144개 전체 등수와 당첨률',rates(more,ranking))}
{details('144개 전체 구간별 추이',periods(more,ranking))}
<h2>결과를 해석할 때</h2>
<p>3019875번과 현재 앱의 당첨 묶음 차이는 +0.79%p였다. 회차 기준 95% 구간은 −2.06~+3.79%p로, 차이가 없을 가능성도 포함한다. 기준과 혼합 방식은 끝자리 한 쌍을 강제한다. 현재 앱은 교체 가능한 후보가 없으면 네 끝자리가 모두 다를 수 있다. 과거 성적만으로 미래 당첨 확률이 높아졌다고 볼 근거는 부족하다.</p>
{details('회차 단위 불확실성 보기','<p>이번 1차 평가에서 같은 회차에서 두 방식의 차이를 구한 뒤, 9회 연속 블록을 원형으로 10만 번 재추출했다. 후기와 초기 변화는 두 구간을 따로 재추출했다. 보정 구간은 사전에 고정한 방식의 118개 비교에 Bonferroni 보정을 적용했다. 과거의 반복 탐색과 사후 확장까지 통제하지는 못한다.</p>'+interval_table(ci))}
{details('설계와 설정 보기','<p>1~64회 준비 후 65회부터 직전 회차까지의 데이터로만 발급했다. 97~126회 시드 24개로 탐색한 뒤 127~156회 시드 384개로 여섯 후보를 고정했다. 이 회차들은 이전 실험에서도 쓴 이력이므로 미사용 미래 검증은 아니다. 당시 개인별 추천 제외 목록은 추정하지 않았다.</p>'+config)}
</main></body></html>"""
with (HERE/'comparison.html').open('x',encoding='utf-8') as f:f.write(html)
files=[f for f in HERE.iterdir() if f.suffix in ('.txt','.java','.py','.html','.json','.sha256') and f.name!='results.json']
files+=[HERE.parent/'eight-directions-345'/f for f in ['Campaign.java','Confirm.java','Directions.java','elect.py','summarize.py','plan.json']]
files+=[HERE.parent/'unified-500-345'/f for f in ['Compare.java','PensionPool.java','history.txt']]
save('results.json',dict(locked=IDS,replication=check,coverage=coverage,sha256={str(f.relative_to(HERE.parent)):stat.digest(f) for f in files}))
