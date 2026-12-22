const $=id=>document.getElementById(id),D=JSON.parse($('payload').textContent),A=D.details[810000000];
const labels=['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등'],levels=['미당첨','7등','6등','5등','4등','3등','1등'];
const digits=[7,6,5,4,3,1],n=x=>x.toLocaleString('ko-KR'),code=x=>String(x).padStart(6,'0');
const get=()=>D.details[$('method').value];
const Table=(cols,rows)=>'<table><thead><tr>'+cols.map(s=>'<th scope="col">'+s+'</th>').join('')+'</tr></thead><tbody>'+rows.join('')+'</tbody></table>';
const Row=(key,entries,attr='')=>'<tr class="'+attr+'"><th scope="row">'+key+'</th>'+entries.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
function compare(x,y){
  let d=y-x;
  return '<div class="'+(d>0?'pos':d<0?'neg':'')+'">'+y+'<small>'+(d===0?'동일':(d>0?'+':'')+d+'회')+'</small></div>';
}
function button(id,sub){
  let k=D.details[id];
  return (k===A?'A':'<button data-id="'+id+'">'+k.name+'</button>')+'<small>'+sub+'</small>';
}
function numbers(r,col,single=false){
  let v=digits.map(i=>r[col+i]);
  return single?v.map((x,i)=>x-(v[i+1]||0)):v;
}
function table(){
  let single=$('kind').value==='single',col=$('scope').value,when=$('period').value;
  let refs=numbers(A[when],col,single);
  $('mode').textContent=single?'각 회차의 최고 등수를 한 번만 셉니다. 7등에서 6등으로 오르면 7등만 집계한 수는 줄어듭니다.':'더 높은 당첨도 포함합니다. 예를 들어 1등 한 번은 모든 열에 한 번씩 들어갑니다. 열끼리 합산하지 마세요.';
  $('overview').innerHTML=Table(['방식',...(single?levels.slice(1):labels)],D.leadRows.map(([id,role])=>{
    const x=D.details[id];
    const v=numbers(x[when],col,single);
    return Row(button(id,role),v.map((z,i)=>x===A?z:compare(refs[i],z)),x===A?'base':get()===x?'pick':'');
  }));
}
function plot(){
  let col=+$('part').value,g=+$('grade').value;
  let count=(x,i)=>x.trace.slice(i*21,i*21+21).filter(v=>v[col]>=g).length;
  let bars=[0,1,2].map(i=>[count(A,i),count(get(),i)]);
  let high=Math.max(1,...bars.flat());
  $('bars').innerHTML=bars.map(([x,y],i)=>'<div><div class="graph"><div>'+x+'<i style="height:'+x/high*74+'px"></i></div><div class="new accent">'+y+'<i style="height:'+y/high*74+'px"></i></div></div><b>'+(283+21*i)+'~'+(303+21*i)+'회</b><small>A '+x+' · 후보 '+y+'</small></div>').join('');
}
function detail(){
  let item=get(),x=item.test,a=A.test;
  let recipe=item.method;
  $('recipe').innerHTML=recipe.text.map(t=>'<p>'+t+'</p>').join('')+(recipe.groups.length?'<div class="scroll" tabindex="0">'+Table(['범위','십만','만','천','백','십'],recipe.groups.map(row=>Row(row[0],row.slice(1))))+'</div>':'');
  let roles=D.leadRows.filter(v=>v[0]===$id()).map(v=>v[1]).join(' · ')||'계열별 사전 대표';
  $('brief').innerHTML='<p><strong>'+item.name+' · '+roles+'</strong> '+D.sources[x.family]+'</p><p>첫 4세트에서 A보다 <b class="pos">'+x.up4+'회 상승</b>, '+(63-x.up4-x.down4)+'회 유지, <b class="neg">'+x.down4+'회 하락</b>했습니다. A의 1등 '+a.f1+'회 중 '+x.keep4+'회가 남고 '+x.add4+'회가 새로 일치했습니다.</p>';
  $('compare').innerHTML=Table(['누적 횟수','A 2세트','후보 2세트','A 4세트','후보 4세트'],digits.map((g,i)=>Row(labels[i],[a['p'+g],compare(a['p'+g],x['p'+g]),a['f'+g],compare(a['f'+g],x['f'+g])])));
  $('which').textContent='A와 '+item.name+' 비교 · 후반 63회';
  $('filter').value=x.up4+x.down4?'changed':'all';
  plot();drawList();
}
function $id(){return +$('method').value}
function match(x,y){
  let m=0;for(let i=1;i<=6&&x%10**i===y%10**i;i++)m++;return m;
}
function tickets(x,y,caption){
  return '<h3>'+caption+'<small>첫 2세트 '+levels[x[4]]+' · 첫 4세트 '+levels[x[5]]+'</small></h3><div class="grid">'+x.slice(0,4).map((v,k)=>{
    let z=code(v),p=match(v,y);
    return '<div class="ticket '+(p===6?'first':p?'hit':'')+'"><small>'+(k+1)+'세트</small><b>'+z.slice(0,6-p)+'<u>'+z.slice(6-p)+'</u></b>'+levels[p]+'</div>';
  }).join('')+'</div>';
}
function show(){
  let i=+$('round').value;
  if($('round').selectedIndex<0)return;
  let [r,g,t]=D.labels[i];
  $('win').textContent=r+'회 당첨 '+g+'조 '+code(t);
  $('old').innerHTML=tickets(A.trace[i],t,'기준 A');
  $('new').innerHTML=tickets(get().trace[i],t,get().name);
  $('back').disabled=$('round').selectedIndex===0;
  $('next').disabled=$('round').selectedIndex===$('round').options.length-1;
  for(let b of $('draws').querySelectorAll('button'))b.setAttribute('aria-pressed',String(+b.dataset.index===i));
}
function drawList(){
  let f=$('filter').value,indices=[];
  get().trace.forEach((x,i)=>{
    let a=A.trace[i][5],v=x[5];
    if(({all:true,changed:a!==v,up:v>a,down:v<a,new:v===6&&a<6,lost:a===6&&v<6})[f])indices.push(i);
  });
  $('draws').innerHTML=!indices.length?'조건에 해당하는 회차가 없습니다.':indices.length>24?indices.length+'개 회차':indices.map(i=>'<button data-index="'+i+'">'+(283+i)+'회</button>').join('');
  $('round').replaceChildren(...indices.map(i=>new Option((283+i)+'회',i)));
  $('cards').hidden=!indices.length;
  if(indices.length)show();
}
function information(){
  let stats=D.allThree,t=D.training,b=D.bound,S=D.simulation,main=D.details[D.roles.primary],aux=D.details[D.roles.auxiliary];
  $('decision').innerHTML='<b>앞 구간에서 고른 두 후보의 후반 1등 기록</b><p>첫 4세트에서 기준 A는 '+A.test.f1+'회, 사전 대표 '+main.name+'번은 '+main.test.f1+'회, 시간순 보조 '+aux.name+'번은 '+aux.test.f1+'회였습니다.</p><p>세 후보를 섞은 조합 중 A의 기존 1등을 모두 지키면서 어느 상위 지표도 줄이지 않고 하나 이상 늘린 조합은 '+n(stats.keep)+'개였습니다. 이 중 같은 조건으로 늘어난 항목은 최대 '+stats.higherCount+'개입니다.</p>';
  $('groupTable').innerHTML=Table(['계열별 대표',...labels],Array.from({length:24},(_,i)=>{
    let id=D.choices['family'+(1+i)],x=D.details[id];
    if(!x)return '';
    return Row(button(id,D.sources[1+i]),numbers(x.test,'f'));
  }));
  $('decision').innerHTML+='<p>추가 20분의 후보 '+D.details[D.roles.extension].name+'번은 세 차례 시간순 비교에서 고른 방식입니다. 후반 63회 첫 4세트 1등은 '+D.details[D.roles.extension].test.f1+'회입니다.</p>';
  $('limitsText').innerHTML='<h3>기존 숫자만 섞을 때의 한계</h3><p>회차별 정답을 알고 같은 세트, 같은 자리에서 A와 세 후보의 숫자 중 가장 유리한 것을 골라도 후반 1등은 첫 4세트 최대 <b>'+b.f[5]+'회</b>, 첫 2세트 최대 '+b.p[5]+'회였습니다. 숫자 차이나 평균으로 새로운 숫자를 만드는 방식에는 이 상한이 적용되지 않습니다.</p>'+
  '<h3>여러 조합을 비교할 때 생기는 우연</h3><p>A의 회차별 일치 자릿수와 네 세트의 발급 번호를 고정하고, 당첨번호의 첫 불일치 자리와 그 왼쪽을 무작위로 바꿨습니다. 가상 이력 '+n(S.n)+'개 중 세 후보를 섞은 조합에서 1등이 A보다 많이 나온 이력은 '+n(S.first)+'개, 상위 다섯 지표가 모두 늘어난 이력은 '+n(S.all)+'개였습니다.</p><p class="note">이번 발급 번호를 고정한 조건부 비교입니다. A와 세 후보를 선택한 과정 또는 이전 추첨에 따라 다음 발급 번호가 바뀌는 과정은 다시 계산하지 않았습니다. 이 비율은 실제 당첨 확률이 아닙니다.</p>';
  $('methodNotes').innerHTML='<p>구간을 반복해서 뽑으며 세부 조합을 '+n(t.proposals)+'번 만들고 그중 '+n(t.retained)+'개를 남겼습니다. 직접 만든 방식과 합쳐 대조군을 제외한 설정 '+n(t.count)+'개를 고정했습니다.</p><p>네 번호와 순서가 2~345회 내내 같으면 하나로 묶었습니다. 일부 후보만 사용한 대조 방식까지 포함하면 '+n(D.counts.unique)+'개, 세 후보를 모두 참조한 조합은 '+n(stats.unique)+'개입니다. 후반 63회 발급 결과만 비교하면 서로 다른 세 후보 조합은 '+n(stats.laterOnly)+'개입니다.</p><p>이 중 두 구간 모두에서 첫 4세트의 상위 다섯 누적 지표가 전부 늘어난 경우는 '+n(stats.bothPeriods)+'개였습니다. 후반 63회에 첫 2세트와 첫 4세트가 동시에 다섯 지표를 높인 조합은 '+n(stats.strict2)+'개, 첫 4세트의 개별 최고 등수 기준으로도 6·5·4·3·1등이 모두 늘어난 조합은 '+n(stats.exact4)+'개였습니다.</p>';
  $('methodNotes').innerHTML+='<p>추가 20분 동안 조건과 자릿수 조합을 '+n(t.extraSteps)+'번 대조해 '+n(t.extraKept)+'개를 남겼습니다. 이 후보도 위의 고정 설정 수에 포함됩니다. 반복 횟수에는 중복이 있으며, 실제 독립적인 후반 추첨은 63회입니다.</p>';
}
for(let id of D.order){
  let d=D.details[id];
  if(d===A)continue;
  let role=D.leadRows.find(a=>a[0]===id);
  $('method').add(new Option(d.name+' · '+(role?role[1]:D.sources[d.test.family]),id));
}
$('method').value=String(D.roles.primary);
for(let k=0;k<6;k++)$('grade').add(new Option(labels[k],k+1));
$('grade').value='6';
for(let id of ['scope','period','kind'])$(id).onchange=table;
$('method').onchange=()=>{table();detail()};
for(let z of ['part','grade'])$(z).onchange=plot;
$('filter').onchange=drawList;
$('round').onchange=show;
$('back').onclick=()=>{$('round').selectedIndex--;show()};
$('next').onclick=()=>{$('round').selectedIndex++;show()};
document.addEventListener('click',ev=>{
  let b=ev.target.closest('button');
  if(b&&b.dataset.id){$('method').value=b.dataset.id;table();detail();$('detail').scrollIntoView({block:'start'});}
  if(b&&b.dataset.index){$('round').value=b.dataset.index;show();}
});
information();table();detail();$('content').hidden=false;
