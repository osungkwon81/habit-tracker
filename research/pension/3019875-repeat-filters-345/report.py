"""Self-contained Korean comparison. Candidate identities are frozen by Explore, not elected here."""
from display import *

def keyed(m):return {int(i):v for i,v in m.items()}
d=read('extended.json')
r=keyed(d['results']);pri=keyed(d['prior']);retro=keyed(d['retrospective'])
pair_check=read('matched.json')
assert pair_check['n']==d['n']
supplement={i:v for i,v in keyed(pair_check['stats']).items() if i>=5}
assert not set(r).intersection(supplement)
r.update(supplement)
cfg=pri|retro
plan=read('search-plan.json')
n=d['n']
parts=[{i:{'all':v['periods'][j]} for i,v in r.items()} for j in range(3)]
baseline=r[0]['all']
a=d['summary']['prior']
b=d['summary']['retrospective']
all_candidates=list(cfg)
def kind(i):
    if i in supplement:return '32회 출현 간격 · '+['제한 없음','3회 이상 제외','3회 이상·3쌍 제외','1·2쌍만','3회 이상이면 60% 재추출'][list(supplement).index(i)]
    return plan['families'][cfg[i]['group']-1] if i in cfg else label(i)
def fmt(i):
    if i in supplement:return f'<b>{i}</b><small>{kind(i).split(" · ")[1]}</small>'
    if i not in cfg:return '<b>'+label(i)+'</b>'
    return f'<b>{i}</b><small>{kind(i)}</small>'
def rule(i):
    return plan['filters'][cfg[i]['rule']]
def diff(i,f):return rate(r[i]['all'],f)-rate(baseline,f)
def wins(i):return r[i]['all']['any']/n
def sets(i):return r[i]['all']['total']/n
def yes(flag):return '<strong>충족</strong>' if flag else '—'
def levels(roster):
    body=[]
    for i in roster:
        e=r[i]
        q=e['all']
        body.append([fmt(i),f"{wins(i):.2f}회",f"{sets(i):.2f}세트",yes(e['gain']),yes(e['rise']),yes(e['stable']),
            f"{diff(i,'sixth'):+.2f}",f"{diff(i,'multi'):+.2f}"])
    return table(['후보','당첨 횟수','당첨 세트 수','둘 다 원본 초과','둘 다 연속 증가','양쪽 재현','6등 이상 차이¹','동시 차이¹'],body)

def breakdown(roster):
    return table(['방법','시드 절반','초기 당첨률','중기','후기','초기 세트¹','중기','후기'],[
        [str(i) if i!=0 else '3019875',['짝수','홀수'][h]]+[pct(v) for v in seg]+[num(v) for v in seg]
        for i in [0,*roster] for h,seg in enumerate(r[i]['halfParts'])])
def drift(roster):
    rows=[]
    for k in roster:
        e=r[k]
        t=e['all']
        rows.append([fmt(k),f"{t['gained']:,}",f"{t['lost']:,}",f"{t['gained']-t['lost']:+,}",
                     f"{t['kept']:,}",f"{t['first']-t['kept']:,}",f"{baseline['first']-t['kept']:,}",f"{t['first']:,}"])
    return table(['방법','새 당첨 묶음','잃은 묶음','순증','1등 유지','새 1등','잃은 1등','1등 합계'],rows)

def setup(roster):
    rows=[]
    for i in roster:
        p=cfg[i]
        rows.append([fmt(i),rule(i),f"{p['window']}회",p['mode'],f"{p['weight']}%",f"{p['mix']}%",p['score']])
    return table(['후보','동일 숫자 조건','기간','모드','가중 추출','혼합 비율','선별 점수'],rows)
def tracker(roster):
    ids=[0,*roster]
    tbl=table(['방법','끝 2자리 이상¹','끝 3자리 이상¹','끝 4자리 이상¹','끝 5자리 이상¹','6자리 일치 건수'],
        [[fmt(i)]+[num(r[i]['all'],field) for field in ['sixth','three','four','five']]+[r[i]['all']['first']] for i in ids])
    return tbl
def section(roster,name,desc):
    ids=[0,*roster,4]
    return f"""<h2>{name}</h2><p>{desc}</p>
    <p>‘당첨 횟수’와 ‘당첨 세트 수’는 189회 동안 매회 4세트를 발급했을 때의 평균이다. ‘양쪽 재현’은 원본 초과와 세 구간 연속 증가를 두 시드 그룹에서 각각 충족한 경우다.</p>
    {levels(roster)}
    <h3>당첨률 및 등수별 결과</h3>{rates(r,ids,fmt)}
    {more('초기·중기·후기 당첨률과 당첨 세트 수',periods(parts,ids,fmt))}
    {more('시드 절반씩 나눠도 같은지 확인',breakdown(roster))}
    {more('1등과 당첨 묶음의 유지·추가·누락',drift(roster))}
    {more('각 자릿수 연속 일치',tracker(roster))}
    {more('원본과 후보의 실제 집계 건수',raw(r,ids,fmt))}
    {more('방식별 반복 숫자 조건과 설정',setup(roster))}"""
def search_rows():
    out=[]
    for label_,phase in [('사전 선별',a),('사후 탐색',b)]:
        for key,title in [('search','1차'),('selection','재선별'),('validation','새 시드')]:
            rec=phase[key]
            if key=='validation':
                vals=[12,rec['gain'],rec['rise'],rec['goal'],rec['stable']]
            else:
                vals=[rec['n'],rec['above'],rec['up'],rec['both'],'—']
            out.append([label_+' · '+title]+[f'{x:,}' if isinstance(x,int) else x for x in vals])
    return table(['단계','비교 수','두 평균 개선','두 지표 증가','두 조건 충족','양쪽 재현'],out)
def ci_trend():
    out=[]
    for k in [0,*pri]:
        for field in ('any','total'):
            entry=d['intervals'][f'{k}/trend/{field}']
            def band(tag):return ' ~ '.join(f'{x:+.2f}' for x in entry[tag])
            out.append([fmt(k),'당첨 묶음' if field=='any' else '당첨 세트',f"{entry['delta']:+.2f}",band('ci95'),band('adjusted')])
    return table(['방법','항목','후기 − 초기','95% 구간','보정 구간'],out)
def bar_chart(default):
    values={}
    for k in [0,*all_candidates,*supplement,1,2,3,4]:
        item=r[k]
        values[k]=dict(name=kind(k) if k<5 else str(k),series=[[rate(t,field) for t in item['periods']] for field in ['any','total','sixth','multi']])
    options=''
    for label_,group in [('156회까지 선별',pri),('사후 탐색',retro),('추가 사후 비교',supplement),('기본 필터와 무작위',[1,2,3,4])]:
        options+=f'<optgroup label="{label_}">'
        for k in group:
            options+=f'<option value="{k}"'+(' selected' if k==default else '')+'>'+ (str(k)+' · ' if k>=5 else '')+kind(k)+'</option>'
        options+='</optgroup>'
    head=f"""<style>select{{font:inherit;max-width:100%;padding:7px 10px;border:1px solid #a4bdb7;background:white;border-radius:6px;color:#19423c;margin:0 6px 8px 0}}figure{{padding:16px 10px 4px;border:1px solid #d6e2df;background:white;border-radius:8px}}figure p{{margin:0}}</style>
    <h2>63회씩 나눈 변화</h2><figure><select id="method" aria-label="비교 방식">{options}</select>
    <select id="metric" aria-label="지표"><option value="0">한 세트 이상 당첨률</option><option value="1">7등 이상 당첨 세트¹</option><option value="2">6등 이상 세트¹</option><option value="3">2세트 동시 당첨률</option></select>
    <p id="legend"></p><svg id="plot" viewBox="0 0 640 260" role="img" aria-label="초기, 중기, 후기 비교"></svg><p id="delta" aria-live="polite"></p></figure>
    <script>const methods={json.dumps(values,ensure_ascii=False)};"""
    return head+"""
    const get=s=>document.getElementById(s);
    function plot(){
      const m=methods[get('method').value], f=Number(get('metric').value);
      const asPct=f===0||f===3;
      const print=v=>(v/(asPct?10:1)).toFixed(2)+(asPct?'%':'');
      const seq=[methods[0].series[f],m.series[f]], flat=seq.flat();
      const low=Math.floor(Math.min(...flat))-2,high=Math.ceil(Math.max(...flat))+2;
      const cols=['#27658d','#007965'];
      const xy=(v,j)=>[126+j*219,204-162*(v-low)/(high-low)];
      let out='';
      for(let j=0;j<5;j++){
        const y=204-j*40.5;out+='<path d="M72 '+y+' H614" stroke="#d8e5e2"/><text x="4" y="'+(y+4)+'">'+print(low+j*(high-low)/4)+'</text>';
      }
      seq.forEach((row,k)=>{
        const pts=row.map(xy);
        out+='<polyline points="'+pts.map(p=>p.join(',')).join(' ')+'" stroke="'+cols[k]+'" stroke-width="3" stroke-dasharray="'+(k?'none':'6 4')+'" fill="none"/>';
        pts.forEach(([x,y],j)=>{
          const adjust=row[j]>seq[1-k][j]||row[j]===seq[1-k][j]&&k?-11:20;
          out+='<circle cx="'+x+'" cy="'+y+'" r="4" fill="'+cols[k]+'"/><text x="'+x+'" y="'+(y+adjust)+'" text-anchor="middle" style="fill:'+cols[k]+';stroke:white;stroke-width:4;paint-order:stroke;font-weight:600">'+print(row[j])+'</text>';
        });
      });
      ['157~219회','220~282회','283~345회'].forEach((v,j)=>out+='<text text-anchor="middle" x="'+(126+j*219)+'" y="246">'+v+'</text>');
      get('plot').innerHTML=out;
      get('legend').innerHTML='<b style="color:'+cols[0]+'">3019875 원본 · 점선</b>　<b style="color:'+cols[1]+'">'+m.name+' · 실선</b>';
      const d=seq[1][2]-seq[1][0];
      get('delta').textContent='후기와 초기 차이 '+(d>0?'+':'')+print(d)+(asPct?'p':'세트 / 1,000묶음');
    }
    get('method').onchange=plot;get('metric').onchange=plot;plot();</script>"""

def values_text(roster):
    positives=[i for i in roster if r[i]['stable']]
    return ', '.join(str(i) for i in positives) or '없음'

candidate=max(pri,key=lambda k:pri[k]['score'])
v=a['validation'];w=b['validation']
header=f"""<aside><b>사전 선별 12개 중 두 지표가 원본보다 높은 후보는 {v['gain']}개였다.</b>
두 지표가 63회씩 세 구간에서 연속 증가하기까지 한 경우는 {v['goal']}개였다. 두 시드 그룹에서 모두 같은 결과를 낸 후보는 {v['stable']}개였다.</aside>
<p>한 세트 이상 당첨된 회차를 한 번으로 센 수와 당첨된 세트를 각각 센 수를 함께 비교했다. 매번 4세트를 발급했다. 두 세트가 함께 당첨되면 당첨 1회와 당첨 2세트로 센다.</p>
<p>157~345회의 189개 추첨을 새 시드 {n:,}개로 반복했다. 방식별 {189*n:,}묶음이며 독립 추첨은 189회다. 실제 구매 결과는 포함하지 않았다.</p>
<p><a href="coverage.html"><b>네 세트 모두 미당첨인 주를 줄이는 방법</b></a></p>
<p><a href="matched.html"><b>최종 두 후보와 전체 이력 비교</b></a>　·　
<a href="filters.html">반복 숫자 필터 3종</a>　·　
<a href="widen.html">후보 288개를 다시 살펴본 결과</a>　·　
<a href="effects.html">출현 간격과 반복 제한의 효과 분리</a></p>
<h2>새 시드에서 다시 비교한 반복 숫자 필터</h2>
{rates(r,range(5))}{units}
<h2>사후 탐색에서 찾은 두 후보</h2>
<p>이전의 시드 45,056개에서 당첨 묶음과 세트가 함께 늘고 6등 이상도 유지한 두 후보를 새 시드에서 다시 확인했다. 157~345회의 결과를 이용해 고른 방법이다. 이 표는 사전 선별 12개와 별도로 집계했다.</p>
{rates(r,[0,17118708,17069556],fmt)}
{more('32회 출현 간격 방식의 세 구간 변화',periods(parts,[0,*supplement],fmt))}
{bar_chart(candidate)}<p class="tiny">처음 표시하는 {candidate}번은 156회까지 선별 점수가 가장 높은 후보다. 방법과 지표를 선택해 구간별 흐름을 비교할 수 있다. 차이를 읽기 위해 세로축 범위가 변한다.</p>
<h2>탐색 단계별 결과</h2>
{search_rows()}
<p>사전 선별은 97~126회에서 시작해 127~156회에서 12개를 확정했다. 이 단계의 세 구간은 각 10회다. 사후 탐색은 157~345회의 당첨 결과를 사용해 별도로 골랐다. 같은 설정이 두 명단에 있으면 최종 재생은 한 번만 했다.</p>
<p>두 그룹 모두 원본을 넘고 연속으로 상승한 후보</p>
<p>사전 선별　<b>{values_text(pri)}</b><br>사후 탐색　<b>{values_text(retro)}</b></p>"""
body=header+section(pri,'156회까지만 보고 선별한 후보','설정 선택 이후의 구간을 비교했다. 과거 다른 실험에도 사용한 추첨이라 독립적인 미래 검증은 아니다.')
body+=more('회차별 원본·무작위 대비 차이와 95% 구간',uncertainty(d['intervals'],pri,fmt))+more('후기와 초기 차이의 95% 구간',ci_trend())
body+=section(retro,'345회까지의 결과를 보고 찾은 사례',f"<strong>사후 탐색 전용이다.</strong> {w['goal']}개가 두 목표를 충족했다. 같은 추첨을 사용해 좋은 사례를 찾아 다시 계산했으므로 실제 예측력이 높아졌다는 근거로 쓸 수 없다.")
body+=f"""<h2>실험 조건</h2>
<p>2·3번째만 끝 한 자리가 같고 네 번호의 끝 두 자리가 모두 다르다. 이웃한 번호는 최소 세 자리가 다르다. 해당 회차 이전의 당첨번호만 사용하며 개인의 과거 저장 제외 목록은 추정하지 않았다. 세트 수가 달라지는 경우나 중간 실패를 성공으로 세지 않았다.</p>
<p>독립·균등 추첨을 가정하면 네 세트가 서로 다른 끝 한 자리 세 개를 포함하므로 한 세트 이상 당첨될 확률은 30%다. 반복한 한 자리가 나오면 둘이 함께 당첨되므로 동시 당첨 확률은 10%다. 여섯 자리 전체가 다른 네 번호의 1등 일치 확률은 100만 분의 4다.</p>
<p>구간 추정은 회차별로 짝지은 차이와 연속 9회 원형 블록을 사용해 10만 번 재표집했다. 사전 후보의 {len(d['intervals'])}개 지표 비교에는 Bonferroni 보정을 적용했다. 1등은 드문 사건이므로 단순 건수와 해당 추첨 수를 표시했다. 같은 자료를 이용한 기존 실험 전체와 사후 탐색까지 보정한 수치는 아니다.</p>
<p class="tiny">상세 설정과 원본은 같은 폴더의 search-plan.json, extended.json, validation.csv, validation-first.csv 및 validation-lock.sha256에 기록했다.</p>"""
html('comparison.html','첫 4세트에서 당첨이 함께 늘었을까?','연금복권 720+　·　3019875번과 12가지 생성 방식',body)
