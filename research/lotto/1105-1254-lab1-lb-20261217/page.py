from metrics import *
import json
sets=[]
for prefix in ['','추가']:
    results=read(root/(prefix+'요약.json'))['data']
    for d in results.values():d.pop('ci');d['solo']={}
    for row in table(root/(prefix+'단독당첨회차.csv'))[1:]:
        k=row[1];li=list(map(int,row[7].split()))
        assert [sum(v>=p for v in li) for p in [1205,1155,1105]]==list(map(int,row[2:5]))
        results[k]['solo'][row[0]]=li
    for k,d in results.items():
        for p in [50,100,150]:
            v=d['bins']['최근'+str(p)]
            assert sum(q>=1255-p for li in d['solo'].values() for q in li)==v['b']
            assert v['j']==len(d['solo'])*p-v['m']+v['b']
    sets.append(results)
template="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>실험실 1 · B4과 L2</title>
<style>body{margin:0 auto;max-width:1100px;padding:24px;color:#15333d;background:#f6f9f9;font:15px/1.65 -apple-system,system-ui,sans-serif;font-variant-numeric:tabular-nums}h1{font-size:27px;margin:0 0 5px}h2{font-size:19px;margin:24px 0 8px}small{color:#48646a}p{margin:5px 0 14px}a,b{color:#00746f}select{font:inherit;padding:7px 12px;background:white;color:inherit;border:1px solid #bacccc;border-radius:6px;margin:5px 12px 5px 4px}.box{overflow:auto}table{border-collapse:collapse;width:100%;background:white;white-space:nowrap;font-size:14px;text-align:right}th,td{padding:10px;border-bottom:1px solid #dce6e5}th{background:#e5eeef}td:first-child,th:first-child{text-align:left;position:sticky;left:0;font-weight:600;background:#edf3f3}.hi td{background:#dcf2eb!important;color:#035c53;font-weight:650}section{padding:10px 14px;background:white;border-left:3px solid #1c877c}summary{cursor:pointer;font-weight:600}</style><main>
<small>로또 6/45 · 1105~1254회 · 탐색 실험</small>
<h1>B4과 L2를 결합한 46개 설정</h1>
<p>고정한 균형형·실험실 2의 20게임과 실험실 1의 10게임을 비교했습니다. 같은 회차의 B4보다 두 확률이 낮아지지 않는 조건에서는 <b>B72</b>가 가장 자주 함께 상승했습니다. B4의 원래 조건을 적용한 S72와 L2를 하한으로 둔 L72도 선택할 수 있습니다. 매회 상승을 유지한 방식은 없습니다.</p>
<label>후보<select id="method"></select></label><label>구분<select id="group"><option value="0">주 실험 71개 시드</option><option value="1">추가 확인 10개 시드</option></select></label>
<h2>계산 확률과 직전 회차 대비 변화</h2><div class="box" id="prob"></div>
<small>자체는 10게임, 합산은 30게임 중 한 장 이상 5등 이상인 확률입니다. 동시 상승·하락은 149번의 전환을 시드별로 합산했습니다. 다음 회차 유지는 동시 상승 후 그 다음 회차에도 두 값이 상승 직전보다 높은 경우입니다.</small>
<h2>과거 당첨번호로 채점한 실적</h2><div id="past" class="box"></div>
<small>등수는 전체 시드의 게임 수 합계입니다. 단독은 고정 20장 모두 빗나간 경우 실험실 1만 당첨된 시드당 평균 회차 수입니다. 같은 회차의 반복 생성은 별도 추첨으로 세지 않습니다.</small>
<h2>시간순으로 분리한 50회씩의 확률</h2><div id="trend" class="box"></div>
<h2>단독 당첨 회차 목록</h2><label>시드 번호<select id="seed"></select></label><section id="solo"></section>
<p><a href="../실험계획.md">실험 계획</a> · <a href="전체비교.csv">전체 비교표</a> · <a href="단독당첨회차.csv">단독 적중 목록</a> · <a href="../선발.md">후보 설명</a></p></main>
<script>
const sets=__DATA__,el=k=>document.getElementById(k),options=ls=>ls.map(x=>'<option>'+x+'</option>').join(''),n=(x,d=2)=>x.toFixed(d),p=(x,d=2)=>n(x,d)+'%';
const table=(id,labels,rows)=>{el(id).innerHTML='<table><tr>'+labels.map(k=>'<th>'+k+'</th>').join('')+'</tr>'+rows.map(r=>'<tr class="'+(r[0]===el('method').value?'hi':'')+'">'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</table>'};
el('method').innerHTML=options(Object.keys(sets[0]).slice(4));el('method').value='B72';
function show(){
const d=sets[+el('group').value],ks=['기존','R32','B4','L2',el('method').value];
table('prob',['방식','자체 평균','합산 평균','동시 상승','동시 하락','다음 회차 유지','최장 연속','L2 유지 장수'],ks.map(k=>{const a=d[k];return [k,...a.mean.map(v=>p(v,5)),a.count,a.down,a.held+' / '+a.possible,a.length,n(a.use)]}));
table('past',['방식','최근 회차 수','자체 적중률','단독 평균','합산 적중률','5등','4등','3등','2등','1등'],[50,100,150].flatMap(l=>ks.map(k=>{const a=d[k].bins['최근'+l];return[k,l,p(a.p),n(a.solo)+'회',p(a.jp),...a.grades]})));
table('trend',['방식','자체 초기','자체 중간','자체 최근','합산 초기','합산 중간','합산 최근'],ks.map(k=>[k,...[0,1].flatMap(i=>['초기50','중간50','최근50'].map(v=>p(d[k].bins[v].prob[i],5)))]));
el('solo').innerHTML=ks.map(k=>{const a=d[k].solo[el('seed').value];return '<p><b>'+k+' · '+a.length+'회</b>　'+a.join(', ')+'</p>'}).join('')}
function start(){el('seed').innerHTML=options(Object.keys(sets[+el('group').value]['기존'].solo));show()}
el('group').onchange=start;el('method').onchange=show;el('seed').onchange=show;start();
</script></html>"""
with (root/'B4-L2비교.html').open('x') as f:f.write(template.replace('__DATA__',json.dumps(sets,ensure_ascii=False,allow_nan=False,separators=(',',':'))))
