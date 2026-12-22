from score import *
import re
def collect(tag,prefix):
    z=read(out/(prefix+'통합.json'))['data']
    with (out/(prefix+'통합단독회차.csv')).open(encoding='utf-8-sig') as f:
        s=list(csv.reader(f))[1:]
    for row in s:
        k=row[1];lst=list(map(int,row[7].split()))
        assert [sum(x>=i for x in lst) for i in (1205,1155,1105)]==list(map(int,row[2:5]))
        z[k].setdefault('solo',{})[row[0]]=lst
    assert len(z)==43
    for k,d in z.items():
        for period in (50,100,150):
            v=d['bins']['최근'+str(period)]
            assert sum(q>=1255-period for lst in d['solo'].values() for q in lst)==v['b']
            assert v['b']+len(d['solo'])*period-v['m']==v['j']
    return z
data=[collect('main',''),collect('extra','추가')]
template="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>실험실 1 · 동시 상승</title>
<style>body{background:#f5f8f8;margin:auto;max-width:1070px;padding:24px;color:#16323b;font:15px/1.65 system-ui;font-variant-numeric:tabular-nums}h1{font-size:26px;margin:0}h2{font-size:19px;margin:24px 0 8px}a,b{color:#006d62}p{margin:7px 0 14px}.box{overflow:auto}table{background:white;width:100%;border-collapse:collapse;text-align:right;white-space:nowrap;font-size:14px}td,th{padding:9px 12px;border-bottom:1px solid #dde6e6}th{background:#e8efef}td:first-child,th:first-child{text-align:left}tr.on td{background:#d7f3ec;color:#065d55;font-weight:650}select{font:inherit;padding:6px 12px;border-radius:6px;margin:5px;border:1px solid #90acab;background:white}small{color:#496168}section{background:white;padding:12px;border-left:3px solid #128476}</style>
<h1>실험실 1의 확률은 함께 올랐을까?</h1>
<p>1105~1254회 · 균형형과 실험실 2의 20게임을 고정했습니다. 실험실 1의 10게임과 세 방식의 30게임에서 한 장 이상 5등 이상을 맞히는 확률을 비교합니다.</p>
<label>후보<select id="method"></select></label><label>시드<select id="panel"><option value="0">주 실험 71개</option><option value="1">추가 확인 10개</option></select></label>
<p><b>S1</b>은 같은 회차 R32보다 두 값이 낮아지지 않도록 제한합니다. <b>X1</b>은 그 제한을 풀었습니다. <b>P32</b>는 R32 선발 후 번호 배치를 바꾸는 별도 진단입니다.</p>
<h2>계산한 확률과 직전 대비 동시 상승</h2>
<div class="box" id="prob"></div>
<small>150회 확률 평균입니다. 각 시드에서 149번씩 비교한 전환을 합산했습니다. 한쪽만 오르거나 유지된 경우는 동시 상승에서 제외합니다.</small>
<h2>과거 당첨번호로 채점한 결과</h2><div class="box" id="past"></div>
<small>단독은 고정 20장이 모두 빗나간 경우 실험실 1만 적중한 시드당 평균 회차입니다. 같은 150회를 여러 시드로 반복했습니다.</small>
<h2>단독 당첨 회차 번호</h2><label>시드 번호<select id="seed"></select></label><section id="list"></section>
<p><a href="결과.md">상세 보고서</a> · <a href="통합비교.csv">등수와 전체 비교</a> · <a href="통합단독회차.csv">단독 회차 내려받기</a></p>
<script>
const sets=__DATA__,el=id=>document.getElementById(id),opt=xs=>xs.map(x=>'<option>'+x+'</option>').join(''),n=(x,i=2)=>x.toFixed(i),p=(x,i=2)=>n(x,i)+'%';
el('method').innerHTML=opt(Object.keys(sets[0]).slice(3));el('method').value='S1';
function make(id,head,vals){el(id).innerHTML='<table><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr>'+vals.map(a=>'<tr class="'+(a[0]===el('method').value?'on':'')+'">'+a.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table>'}
function render(){let d=sets[+el('panel').value],ks=['기존','D-V','R32',el('method').value];
make('prob',['방식','자체 확률','합산 확률','동시 상승','동시 하락','최장 연속 상승','자체 하락','합산 하락'],ks.map(k=>{let v=d[k];return [k,...v.mean.map(x=>p(x,5)),v.count,v.down,v.best,...v.reduce]}));
make('past',['방식','최근 회차 수','자체 적중률','단독 평균','합산 적중률','5등','4등','3등','2등','1등'],[50,100,150].flatMap(l=>ks.map(k=>{let v=d[k].bins['최근'+l];return[k,l,p(v.p),n(v.solo)+'회',p(v.jp),...v.grade]})));
el('list').innerHTML=ks.map(k=>{let s=d[k].solo[el('seed').value];return '<p><b>'+k+' · '+s.length+'회</b>　'+s.join(', ')+'</p>'}).join('')}
function start(){el('seed').innerHTML=opt(Object.keys(sets[+el('panel').value]['기존'].solo));render()}
el('panel').onchange=start;el('seed').onchange=el('method').onchange=render;start()
</script></html>"""
with (out/'동시상승비교.html').open('x') as f:f.write(template.replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)))
for href in re.findall(r'\]\(([^)]+)\)',(out/'결과.md').read_text()):
    assert (out/href).is_file(),href
print('tables and report links verified',int(time.time()))
