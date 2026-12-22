const state={k:"4",range:"all",kind:"cum",filter:"first"};
const g=id=>document.getElementById(id);
const fmt=x=>x.toLocaleString("ko-KR",{maximumFractionDigits:2});
const ranks=["미당첨","7등","6등","5등","4등","3등","1등"];
const heads=ranks.slice(1).map((x,i)=>x+(i<5?" 이상":""));
const th=(s,c="")=>'<td class="'+c+'">'+s+'</td>';
const tr=(v,c="")=>'<tr class="'+c+'">'+v.join("")+'</tr>';
function table(id,header,rows){
  g(id).innerHTML='<table><thead><tr>'+header.map(h=>'<th scope="col">'+h+'</th>').join("")+'</tr></thead><tbody>'+rows.join("")+'</tbody></table>';
}
function values(x){
  return x.map((n,i)=>th(n>0&&n<.005?"<0.005":fmt(n),n===0?"zero":i===x.length-1?"green":""));
}
function textNum(v,y){
  let i=6;
  while(i&&v[i-1]===y[i-1])i--;
  return '<span class="num">'+v.slice(0,i)+'<b>'+v.slice(i)+'</b></span>';
}
function render(){
  document.querySelectorAll("[data-key] button").forEach(x=>x.setAttribute("aria-pressed",String(state[x.parentElement.dataset.key]===x.dataset.v)));
  const {k,range,kind,filter}=state;
  const f=k==="4",j=f?1:0,off=f?6:0;
  const get=(name,period=range)=>data.stats[name][k][period].cum;
  const opts=["A","walk","wide","control","exclude"];
  g("focus").textContent="첫 "+k+"세트 · 최고 등수 기준";
  table("method",["방법",...(kind==="cum"?heads:ranks)],opts.map(n=>{
      const r=data.stats[n][k][range],v=r.cum;
      const x=kind==="cum"?v:[r.n-v[0],...v.map((t,i)=>Math.max(0,t-(v[i+1]||0)))];
      return tr([th(data.names[n]),...values(x)],n==="A"?"group":"");
  }));
  g("grade").textContent=(kind==="cum"?"예를 들어 1등 한 번은 7등 이상부터 1등까지 모든 칸에 포함됩니다.":"한 회차를 최고 등수 한 칸에만 셉니다.")+
    " 무작위 대조 두 행은 반복 실험의 평균입니다.";
  g("finding").textContent=(range==="all"?"2~345회":"283~345회")+"에서 고정 A의 1등은 "+get("A")[5]+"회입니다. 매회 다시 고른 두 방법은 각각 "+get("walk")[5]+"회와 "+get("wide")[5]+"회였습니다.";
  const p=data.panels;
  g("panels").textContent="후보 64·256·512개와 전체·최근 63·126회 조합을 "+fmt(p.n/9)+"개의 난수 시작값으로 반복했습니다. 아래는 전체 344회에서 첫 "+k+"세트가 해당 등수 이상을 기록한 횟수의 평균입니다. 독립 추첨 자료가 늘어난 것은 아닙니다.";
  table("stability",["자리마다 비교한 수","참고 이력",...heads],Object.entries(p.groups).map(([name,series])=>{
    const [n,w]=name.split("-");
    return tr([th(n+"개"),th(w==="0"?"전체":w+"회"),...values(series.slice(off,off+6).map(t=>t.avg))]);
  }));
  const series=g("series").value;
  table("blocks",["구간","7등 이상 비율",...heads],data.stats[series][k].periods.map((x,i)=>{
    let pct=100*x.cum[0]/x.n;
    return tr([th(data.periods[i].join("~")+"회"),th('<span class="spark">'+pct.toFixed(1)+'%<div><i style="width:'+pct+'%"></i></div></span>'),...values(x.cum)]);
  }));
  table("third",["방법","2~282회<br>5등 이상","283~345회<br>5등 이상","전체<br>5등 이상","전체<br>4등 이상","전체<br>3등 이상","전체<br>1등"],["A","third","gate"].map(n=>
    tr([th(data.names[n]),...values([get(n,"train")[2],get(n,"later")[2],...get(n,"all").slice(2)])],n==="A"?"group":"")));
  const q=data.compatible[k];
  const a=get("A","all");
  table("split",["검사","확인한 회차","7등 이상","6등 이상","5등 이상","1등"],[
    tr([th("순서대로 계산"),th("344회"),...values([a[0],a[1],a[2],a[5]])],"group"),
    tr([th("기존 간격 통과"),th(q.passCount+"회"),...values([q.passed[0],q.passed[1],q.passed[2],q.passed[5]])]),
    tr([th("간격 때문에 거부"),th(q.failed+"회","warn"),...values([q.blocked[0],q.blocked[1],q.blocked[2],q.blocked[5]])])
  ]);
  const missing=q.first.filter(x=>!q.allowedFirst.includes(x));
  g("blocked").textContent="거부된 회차의 등수는 발급할 수 있었다고 가정한 A의 원래 결과입니다. "+(f?"두 묶음을 모두 받아야 통과로 셌습니다. ":"첫 묶음만 검사했습니다. ")+"거부 조건에 걸린 1등 회차는 "+missing.join("·")+"회입니다.";
  const comp=data.compat.scores[k];
  g("compat").textContent="기존 조건을 유지하는 추가 실험에서는 두 번호가 충분히 다르지 않을 때 묶음의 둘째만 바꿨습니다. 4~345회에 첫 "+k+"세트의 원래 1등 "+comp.original[5]+"회 중 "+comp.kept+"회가 남았습니다.";
  const m=data.sales[k];
  table("sale",["방식",...heads],[tr([th("교체 전"),...values(m.old4.common.base)],"group"),
      ...[["old4","기존 끝 4자리 보존"],["old5fallback","끝 5자리 우선"],["A5","끝 5자리 보존"]].map(([id,t])=>tr([th(t),...values(m[id].common.cum)]))]);
  table("positions",["품절 위치","기존 1등 중 손실","남은 1등","남은 3등 이상"],m.A5.common.detail.map((v,i)=>
     tr([th((i+1)+"번째만 교체"),th(fmt(m.A5.common.base[5]-v[5])+"회"),th(fmt(v[5])+"회"),th(fmt(v[4])+"회")])));
  const focus=g("case").value;
  const r=data.rounds.filter(x=>filter==="all"||filter==="recent"&&x.r>282||filter==="first"&&x.A[j]===6||
      filter==="fail"&&(x.gaps[0]<3||f&&x.gaps[2]<3));
  g("detailinfo").textContent="총 "+r.length+"회 · 뒤부터 이어서 맞은 숫자를 녹색으로 표시합니다. 마지막 열은 고정 A의 기존 묶음 조건 통과 여부입니다.";
  table("details",["회차","당첨번호",...Array.from({length:+k},(_,i)=>(i+1)+"세트"),"최고 등수","A 간격"],r.map(e=>{
    const ok=e.gaps[0]>=3&&(!f||e.gaps[2]>=3);
    return tr([th(e.r+"회"),th('<span class="num">'+e.y+'</span>'),...e[focus].slice(2,2+Number(k)).map(x=>th(textNum(x,e.y))),
      th(ranks[e[focus][j]],e[focus][j]===6?"green":""),th(ok?"통과":"거부",ok?"":"warn")]);
  }));
  g("details").scrollTop=0;
  if(typeof extras==="function")extras();
}
document.querySelectorAll("[data-key] button").forEach(b=>b.addEventListener("click",()=>{state[b.parentElement.dataset.key]=b.dataset.v;render();}));
["case","series"].forEach(id=>g(id).addEventListener("change",render));
render();
