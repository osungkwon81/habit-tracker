const $=id=>document.getElementById(id),D=JSON.parse($("payload").textContent),A=D.detail[0],R=D.roles;
const grade=['미당첨','7등','6등','5등','4등','3등','1등'],upper=['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등'];
const indexes=[7,6,5,4,3,1],pretty=x=>Number(x).toLocaleString('ko-KR'),code=x=>String(x).padStart(6,'0');
const pick=()=>+$('case').value,cur=()=>D.detail[pick()];
const tab=(head,rows)=>'<table><thead><tr>'+head.map(t=>'<th scope="col">'+t+'</th>').join('')+'</tr></thead><tbody>'+rows.join('')+'</tbody></table>';
const line=(t,cells,cls='')=>'<tr class="'+cls+'"><th scope="row">'+t+'</th>'+cells.map(v=>'<td>'+v+'</td>').join('')+'</tr>';
function values(v,col,one=false){
  let arr=indexes.map(g=>v[col+g]);
  return one?arr.map((u,i)=>u-(arr[i+1]||0)):arr;
}
function link(id,title){
  return id?'<button data-case="'+id+'">'+id+'</button><small>'+title+'</small>':'기준 A';
}
function delta(a,b){
  let d=b-a;
  return '<div class="'+(d>0?'plus':d<0?'minus':'')+'">'+b+'<small>'+(d===0?'동일':(d>0?'+':'')+d+'회')+'</small></div>';
}
function overview(){
  const col=$('scope').value,one=$('kind').value==='one',arr=values(A.test,col,one);
  const labels=['번호',...(one?grade.slice(1):upper)];
  const record=(id,title)=>{
    let v=values(D.detail[id].test,col,one);
    return line(link(id,title),id?v.map((m,j)=>delta(arr[j],m)):v,id===0?'base':id===pick()?'selected':'');
  };
  $('hint').textContent=one?'한 회차의 최고 등수 하나만 셉니다. 미당첨 회차는 표에 포함하지 않았습니다.':'1등은 그보다 낮은 모든 등수 이상에도 포함됩니다. 열을 서로 더하지 마세요.';
  $('scoresTable').innerHTML=tab(labels,[record(0),record(R.same,'일의 자리 고정'),record(R.independent,'여섯 자리 독립')]);
  const random=(u,title)=>{
    let x=D.totals[u].all.average,vals=col==='p'?x.slice(0,6):x.slice(6);
    if(one)vals=vals.map((e,i)=>e-(vals[i+1]||0));
    return line(title,vals.map(n=>n.toFixed(3)));
  };
  $('random').innerHTML=tab(labels,[random('control','A 끝자리 유지 평균'),record(R.control,'고정 무작위 대표'),random('random','전체 무작위 평균'),record(R.random,'독립 무작위 대표')]);
  $('tails').innerHTML=tab(labels,[record(0),...D.highlights.slice(4).map(([id,t])=>record(id,t))]);
  $('family').innerHTML=tab(labels,D.names.map((n,i)=>record(R['group'+i],n)));
}
function info(){
  let f=D.totals.same,g=D.totals.independent,t=D.meta;
  const upperbound=x=>x.filtered?x.filtered.maximum[11]+'회':'해당 설정 없음';
  $('lim').innerHTML='<p>일의 자리를 고정한 방식 중 6등 이상과 5등 이상이 A보다 모두 늘어난 경우는 <b>'+pretty(f.all.higher56)+'개</b>였습니다. 첫 4세트 1등 최다 기록은 <b>'+upperbound(f)+'</b>입니다.</p>'+
    '<p>여섯 자리 전체를 새로 뽑은 '+pretty(g.unique)+'개 중 7등 이상 횟수가 A에 도달한 설정은 <b>'+pretty(g.eligible)+'개</b>였습니다. 이 조건에서 1등 최다 기록은 <b>'+upperbound(g)+'</b>입니다.</p>'+
    '<p class="note">각 행은 하나의 실제 설정입니다. 사후 기록은 상위 다섯 기준에서 A보다 좋아진 항목이 많은 순으로 골랐습니다. 1등 최다와 7등 이상 최다는 별도로 표시합니다. 한 설정이 여러 항목에 해당하면 한 번만 표시합니다.</p>';
  $('methods').innerHTML='<p>훈련 구간에서 '+pretty(t.step)+'번 규칙을 구성해 '+pretty(t.kept)+'개를 남겼습니다. 다른 방식과 무작위 대조군까지 합쳐 총 '+pretty(t.total)+'개 설정을 고정했습니다. 반복 횟수에는 동일한 규칙이 포함될 수 있습니다.</p><div class="scroller" tabindex="0">'+
    tab(['방법','설정 수','전체 발급 중복 제거','후반 발급 중복 제거','7등 이상 유지','목표 달성'],['same','independent','control','random'].map((n,i)=>{
      let s=t.groups[n],v=D.totals[n];return line(['일의 자리 고정','여섯 자리 독립','고정 무작위','독립 무작위'][i],[s.total,s.distinct,s.later,v.eligible,v.passed].map(pretty));
    }))+'</div><p class="note">발급 중복은 4세트의 여섯 자리 번호와 순서를 비교해 각 비교군 안에서 제거했습니다. 7등 이상 유지와 목표 달성은 전체 발급 중복을 제거한 기준입니다.</p>';
}
function graph(){
  let pos=+$('region').value,g=+$('rank').value;
  const count=(obj,i)=>obj.trace.slice(21*i,21*(i+1)).filter(q=>q[pos]>=g).length;
  let data=[0,1,2].map(i=>[count(A,i),count(cur(),i)]);
  let peak=Math.max(1,...data.flat());
  $('bars').innerHTML=data.map(([a,b],i)=>'<div><div class="bars"><div>'+a+'<i style="height:'+a/peak*80+'px"></i></div><div class="accent">'+b+'<b style="height:'+b/peak*80+'px"></b></div></div><strong>'+(283+21*i)+'~'+(303+21*i)+'회</strong><small>A '+a+' · 후보 '+b+'</small></div>').join('');
}
function details(){
  let x=cur(),m=x.test;
  $('desc').innerHTML='<p><strong>'+pick()+'번 · '+x.name+'</strong></p><p>'+x.description+'</p><p>첫 4세트에서 A와 같은 회차에 적중한 경우는 '+m.shared4+'회입니다. 최고 등수는 <b class="plus">'+m.up4+'회 상승</b>, '+(63-m.up4-m.down4)+'회 동일, <b class="minus">'+m.down4+'회 하락</b>했습니다. A의 1등 '+A.test.f1+'회 중 '+m.kept4+'회를 지켰고 새로운 1등은 '+m.new4+'회였습니다.</p>';
  $('matrix').innerHTML=tab(['누적 횟수','A 2세트','후보 2세트','A 4세트','후보 4세트'],indexes.map((g,i)=>{
    let a=A.test['p'+g],b=A.test['f'+g];return line(upper[i],[a,delta(a,m['p'+g]),b,delta(b,m['f'+g])]);
  }));
  $('issued').textContent='기준 A와 '+pick()+'번 · 첫 4세트 기준';
  $('filter').value=m.up4+m.down4?'change':'any';
  graph();listDraws();
}
function tiles(path,t,caption){
  return '<h3>'+caption+'<small>첫 2세트 '+grade[path[4]]+' · 첫 4세트 '+grade[path[5]]+'</small></h3><div class="grid">'+path.slice(0,4).map((v,k)=>{
    let z=0;while(z<6&&v%10**(z+1)===t%10**(z+1))z++;
    let s=code(v);
    return '<div class="tile '+(z>0?'hit':'')+'"><small>'+(k+1)+'세트</small><b>'+s.slice(0,6-z)+'<u>'+s.slice(6-z)+'</u></b>'+grade[z]+'</div>';
  }).join('')+'</div>';
}
function show(){
  if($('draw').selectedIndex<0)return;
  let i=+$('draw').value,[r,g,t]=D.labels[i];
  $('target').textContent=r+'회 '+g+'조 '+code(t);
  $('old').innerHTML=tiles(A.trace[i],t,'기준 A');
  $('new').innerHTML=tiles(cur().trace[i],t,pick()+'번');
  $('prev').disabled=$('draw').selectedIndex===0;
  $('next').disabled=$('draw').selectedIndex===$('draw').options.length-1;
  for(let btn of $('choices').querySelectorAll('button'))btn.setAttribute('aria-pressed',String(+btn.dataset.round===i));
}
function listDraws(){
  let indices=[];
  cur().trace.forEach((row,i)=>{
    let a=A.trace[i][5],b=row[5];
    if(({any:true,change:a!==b,up:b>a,down:b<a,top:b===6,missing:a===6&&b!==6})[$('filter').value])indices.push(i);
  });
  $('round').hidden=!indices.length;
  $('draw').replaceChildren(...indices.map(i=>new Option((283+i)+'회',i)));
  $('choices').innerHTML=indices.length>24?indices.length+'개 회차':indices.length?indices.map(i=>'<button data-round="'+i+'">'+(283+i)+'회</button>').join(''):'해당하는 회차가 없습니다.';
  if(indices.length)show();
}
for(let i of D.order)if(i)$('case').add(new Option(i+' · '+D.detail[i].label,i));
$('case').value=String(R.same);
for(let j=1;j<=6;j++)$('rank').add(new Option(upper[j-1],j));
$('rank').value='2';
$('case').onchange=()=>{overview();details();};
$('scope').onchange=$('kind').onchange=overview;
$('rank').onchange=$('region').onchange=graph;
$('filter').onchange=listDraws;$('draw').onchange=show;
$('prev').onclick=()=>{$('draw').selectedIndex--;show()};
$('next').onclick=()=>{$('draw').selectedIndex++;show()};
document.addEventListener('click',e=>{
  let b=e.target.closest('button');if(!b)return;
  if(b.dataset.case){$('case').value=b.dataset.case;overview();details();$('pick').scrollIntoView({block:'start'});}
  if(b.dataset.round){$('draw').value=b.dataset.round;show();}
});
info();overview();details();$('live').hidden=false;
