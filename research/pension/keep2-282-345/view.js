const $=id=>document.getElementById(id),D=JSON.parse($('payload').textContent),A=D.items[0],R=D.roles;
const names=['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등'],grade=['미당첨','7등','6등','5등','4등','3등','1등'];
const ranks=[7,6,5,4,3,1],n=x=>x.toLocaleString('ko-KR'),code=x=>String(x).padStart(6,'0');
const id=()=>+$('case').value,current=()=>D.items[id()];
const row=(key,items,cls='')=>'<tr class="'+cls+'"><th scope="row">'+key+'</th>'+items.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
const table=(a,b)=>'<table><thead><tr>'+a.map(x=>'<th scope="col">'+x+'</th>').join('')+'</tr></thead><tbody>'+b.join('')+'</tbody></table>';
const link=(k,title)=>k?'<button data-case="'+k+'">'+k+'</button><small>'+title+'</small>':'기준 A';
const change=(a,b)=>'<div class="'+(a<b?'plus':a>b?'minus':'')+'">'+b+'<small>'+(a===b?'동일':(b>a?'+':'')+(b-a)+'회')+'</small></div>';
const vector=(x,p,single=false)=>{
  const v=ranks.map(g=>x.score[p+g]);
  return single?v.map((u,i)=>u-(v[i+1]||0)):v;
};
function overview(){
  let p=$('scope').value,one=$('kind').value==='single';
  let cols=['방식',...(one?grade.slice(1):names)],a=vector(A,p,one);
  const line=(k,title)=>{
    let v=vector(D.items[k],p,one);
    return row(link(k,title),k?v.map((x,j)=>change(a[j],x)):v,k===0?'base':k===id()?'selected':'');
  };
  let av=D.stats.random.average.slice(p==='p'?0:6,p==='p'?6:12);
  if(one)av=av.map((x,i)=>x-(av[i+1]||0));
  $('hint').textContent=one?'회차마다 가장 높은 등수 한 번만 셉니다. 상위로 올라가면 6등만 집계한 횟수는 줄어들 수 있습니다.':'더 높은 등수도 포함합니다. 1등은 모든 열에 한 번씩 들어가므로 열끼리 더하지 마세요.';
  $('primary').innerHTML=table(cols,[line(0),line(R.winner,'사전 대표'),line(R.control,'무작위 사전 대표'),row('무작위 평균',av.map(v=>v.toFixed(3)))]);
  $('approaches').innerHTML=table(cols,[line(0),...['자리별','백·천 동시','만·십만 동시','두 자리씩','네 자리 별도 방식'].map((x,j)=>line(R['kind'+j],x))]);
  let ids=[R.test_best,R.test_five,R.test_first,R.test_pair];
  let tags=['개선 항목 우선','5등 이상 최다','1등 최다 중 상위','첫 2세트 우선'];
  $('top').innerHTML=table(cols,[line(0),...ids.map((k,i)=>ids.indexOf(k)===i?line(k,tags[i]):'')]);
  $('family').innerHTML=table(cols,[line(0),...D.labels.slice(1).map((x,i)=>line(R['group'+(i+1)],x))]);
  let s=D.stats.test,w=D.stats.random;
  let offset=p==='f'?6:0;
  $('stats').innerHTML=table(['누적 기준','실험 최다','A 초과','무작위 최다','무작위 A 초과'],names.slice(2).map((v,k)=>{
    let j=offset+2+k;return row(v,[s.max[j]+'회',n(s.more[j])+'개',w.max[j]+'회',n(w.more[j])+'개']);
  }));
  $('research').innerHTML='<b>첫 4세트의 상위 등수</b><p>5등 이상은 최대 '+s.max[8]+'회, 4등 이상은 최대 '+s.max[9]+'회, 3등 이상은 최대 '+s.max[10]+'회, 1등은 최대 '+s.max[11]+'회였습니다. 각 최대치는 서로 다른 방식에서 나올 수 있습니다.</p><p class="note">첫 4세트의 네 기준을 모두 넘긴 설정은 '+n(s.passed)+'개, 첫 2세트까지 모두 넘긴 설정은 '+n(s.both)+'개였습니다.</p>';
}
function graph(){
  const p=+$('nsets').value,d=+$('grade').value;
  const count=(v,i)=>v.trace.slice(21*i,21*i+21).filter(r=>r[p]>=d).length;
  const pairs=[0,1,2].map(i=>[count(A,i),count(current(),i)]),limit=Math.max(1,...pairs.flat());
  $('bars').innerHTML=pairs.map(([x,y],i)=>'<div><div class="bars"><div>'+x+'<i style="height:'+x/limit*80+'px"></i></div><div class="accent">'+y+'<b style="height:'+y/limit*80+'px"></b></div></div><b>'+(283+i*21)+'~'+(303+21*i)+'회</b><small>A '+x+' · 후보 '+y+'</small></div>').join('');
}
function tickets(trace,t,title){
  return '<h3>'+title+'<small>첫 2세트 '+grade[trace[4]]+' · 첫 4세트 '+grade[trace[5]]+'</small></h3><div class="grid">'+trace.slice(0,4).map((v,i)=>{
    let s=code(v),m=0;for(let j=1;j<=6&&v%10**j===t%10**j;j++)m++;
    return '<div class="tile '+(m>1?'hit':'')+'"><small>'+(i+1)+'세트</small><b>'+s.slice(0,6-m)+'<u>'+s.slice(6-m)+'</u></b>'+grade[m]+'</div>';
  }).join('')+'</div>';
}
function draw(){
  const j=+$('draw').value,[r,g,t]=D.truth[j];
  $('target').textContent=r+'회 '+g+'조 '+code(t);
  $('old').innerHTML=tickets(A.trace[j],t,'기준 A');
  $('new').innerHTML=tickets(current().trace[j],t,id()+'번');
  $('prev').disabled=j===0;$('next').disabled=j===62;
  for(let b of $('opportunities').querySelectorAll('button'))b.closest('tr').classList.toggle('active',+b.dataset.draw===j);
}
function details(){
  let item=current(),s=item.score,x=item.prior;
  $('description').innerHTML='<strong>'+id()+'번 · '+item.name+'</strong><p>'+item.how+'</p><p class="note">훈련 252회에서 첫 4세트 5등 이상 '+x.f5+'회, 1등 '+x.f1+'회였습니다. 아래는 후반 63회 결과입니다.</p>';
  $('compare').innerHTML=table(['누적 횟수','A 2세트','후보 2세트','A 4세트','후보 4세트'],ranks.map((g,i)=>{
    let a=A.score['p'+g],b=A.score['f'+g];
    return row(names[i],[a,change(a,s['p'+g]),b,change(b,s['f'+g])]);
  }));
  $('changes').innerHTML='첫 4세트에서 <b class="plus">'+s.up+'회 상승</b>, '+(63-s.up-s.down)+'회 유지, <b class="minus">'+s.down+'회 하락</b>했습니다. A의 1등 '+A.score.f1+'회 중 '+s.kept+'회를 지키고 새로운 1등이 '+(s.f1-s.kept)+'회 나왔습니다.';
  $('caption').textContent='기준 A와 '+id()+'번 · 행마다 일치한 세트 한 개';
  let list=[],first=null;
  A.trace.forEach((rec,i)=>{
    if(rec[5]<2)return;
    let [r,g,t]=D.truth[i],k=rec.slice(0,4).findIndex(z=>z%100===t%100),v=item.trace[i];
    if(first===null)first=i;
    list.push(row('<button data-draw="'+i+'">'+r+'회</button>',[k+1,code(t),code(rec[k]),grade[rec[5]],code(v[k]),grade[v[5]]]));
  });
  $('opportunities').innerHTML=table(['회차','세트','당첨번호','A','A 등수','새 번호','새 등수'],list);
  $('draw').value=String(first===null?0:first);
  graph();draw();
}
function init(){
  let d=D.counts;
  $('protocol').innerHTML='<p>훈련 자료에서 규칙을 '+n(D.steps)+'번 구성해 '+n(D.retained)+'개를 남겼습니다. 반복 횟수에는 중복이 있습니다. 각 부문의 발급 번호와 순서를 비교해 동일한 결과를 묶었습니다.</p><div class="scroller" tabindex="0">'+table(['구분','설정 수','전체 중복 제거','후반 중복 제거'],[row('실험',[d.test.settings,d.test.unique,d.test.targets].map(n)),row('무작위',[d.random.settings,d.random.unique,d.random.targets].map(n))])+'</div>';
  for(let i of D.order)$('case').add(new Option(i+' · '+D.items[i].label,i));
  for(let i=0;i<6;i++)$('grade').add(new Option(names[i],i+1));
  D.truth.forEach(([r],i)=>$('draw').add(new Option(r+'회',i)));
  $('grade').value='3';$('case').value=String(R.winner);
  $('scope').onchange=$('kind').onchange=overview;
  $('case').onchange=()=>{overview();details()};
  $('grade').onchange=$('nsets').onchange=graph;
  $('draw').onchange=draw;
  $('prev').onclick=()=>{$('draw').selectedIndex--;draw()};
  $('next').onclick=()=>{$('draw').selectedIndex++;draw()};
  document.addEventListener('click',e=>{
    let b=e.target.closest('button');if(!b)return;
    if(b.dataset.case){$('case').value=b.dataset.case;overview();details();$('caseDetails').scrollIntoView({block:'start'});}
    if(b.dataset.draw){$('draw').value=b.dataset.draw;draw();}
  });
  overview();details();$('live').hidden=false;
}
init();
