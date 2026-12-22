const node=id=>document.getElementById(id);
const state={k:"4",b:"6",s:"primary",g:"cum",filter:"top",pick:3};
const grades=["미당첨","7등","6등","5등","4등","3등","1등"];
const heads=grades.slice(1).map((x,i)=>i===5?x:x+" 이상");
const fmt=x=>x.toLocaleString("ko-KR",{maximumFractionDigits:2});
const plus=x=>(x>0?"+":"")+fmt(x);
const cell=(v,c="")=>'<td class="'+c+'">'+v+'</td>';
const tr=(a,c="")=>'<tr class="'+c+'">'+a.join("")+'</tr>';
const table=(id,header,body)=>node(id).innerHTML='<table><thead><tr>'+header.map(x=>'<th scope="col">'+x+'</th>').join("")+'</tr></thead><tbody>'+body.join("")+'</tbody></table>';
const entries=[{phase:0,id:"A",primary:T.baseline,mean:T.baseline,audit:T.referenceAudit},...T.reviews];
const tag=i=>i?i+"차":"A";
const rowName=i=>i?tag(i)+" · "+entries[i].id+'<small>'+["","빈도와 전이","유사 구간","첫 묶음 선택","한 세트 교체","십의 자리 보정","이전 오차"][i]+"</small>":"고정 A";
const short=i=>i?tag(i)+" · "+entries[i].id:"고정 A";
const flag=(i,selected)=>i===0?"ref":i===selected?"pick":"";
const nums=v=>v.map((z,i)=>cell(z>0&&z<.005?"<0.005":fmt(z),!z?"dim":i===v.length-1?"right":""));
function marked(x,y){
  let i=6;while(i>0&&x[i-1]===y[i-1])--i;
  return '<span class="num">'+x.slice(0,i)+'<b>'+x.slice(i)+'</b></span>';
}
function render(){
  const {s,k,b,g,filter,pick}=state;
  node("pick").value=String(pick);node("pick2").value=String(pick);
  document.querySelectorAll("[data-key] button").forEach(e=>e.setAttribute("aria-pressed",String(e.dataset.v===state[e.parentElement.dataset.key])));
  const n=+k,index=n===2?0:1,off=index*6,span=T.periods[b],total=span[1]-span[0]+1;
  const v=(d,p=b)=>d[s][p].slice(off,off+6);
  const cmp=x=>g==="cum"?x:[total-x[0],...x.map((y,i)=>y-(x[i+1]||0))];
  const entry=entries[pick];
  node("title").textContent=span.join("~")+"회 · 첫 "+k+"세트";
  table("compare",["후보",...(g==="cum"?heads:grades)],entries.map((d,i)=>tr([cell(rowName(i)),...nums(cmp(v(d)))],flag(i,pick))));
  node("note").textContent=(g==="cum"?"상위 등수는 하위 등수 이상 횟수에도 포함되므로 열을 합하지 않습니다.":"미당첨을 포함해 한 회차를 한 칸에만 셉니다.")+
    (s==="mean"?" 소수는 새 난수 128개에 대한 평균입니다.":" 미리 정한 첫 난수에서 나온 대표 기록입니다.");
  const diff=v(entry).map((x,i)=>x-v(entries[0])[i]);
  node("finding").textContent=short(pick)+"을 A와 비교하면 7등 이상 "+plus(diff[0])+"회, 6등 이상 "+plus(diff[1])+"회, 1등 "+plus(diff[5])+"회입니다.";
  const change=(x,ref)=>cell(fmt(x)+" ("+plus(x-ref)+")",x<ref?"down":x>ref?"right":"");
  table("changes",["후보","전체 7등 이상","전체 6등 이상","전체 1등","후반 7등 이상","후반 6등 이상","후반 1등","기준"],T.reviews.map(d=>{
      const cells=[cell(short(d.phase))];
      [6,5].forEach(p=>[6,7,11].forEach(j=>cells.push(change(d.primary[p][j],T.baseline[p][j]))));
      cells.push(cell(d.promising?"유지":"미달",d.promising?"right":""));
      return tr(cells,flag(d.phase,pick));
  }));
  const method=entry.method;
  node("idea").innerHTML='<p><strong>'+method.input+'</strong></p><p>'+[method.decision,method.idea].filter(Boolean).join(" ")+"</p>"+
    '<p class="hint">이 구간에서 '+fmt(entry.tried)+'개 설정을 계산하고 중복을 제외한 '+fmt(entry.distinct)+'개를 비교했습니다.</p>';
  table("curve",["구간","7등 이상 비율",...heads],T.periods.slice(0,6).map(([x,y],i)=>{
     const z=v(entry,i),pct=z[0]/(y-x+1)*100;
     return tr([cell(x+"~"+y+"회"),cell(pct.toFixed(1)+'%<span class="track"><i style="width:'+pct+'%"></i></span>'),...nums(z)]);
  }));
  const deltas=entry.changes[b==="5"?"later":"all"].slice(off,off+6);
  table("switch",["대표와 A 비교",...heads],[tr([cell("새로 적중"),...nums(deltas.map(x=>x.gain))]),tr([cell("기존 적중 손실"),...nums(deltas.map(x=>x.loss))])]);
  node("swap").textContent="이 표는 "+(b==="5"?"후반 63회":"전체 344회")+"의 첫 "+k+"세트 대표 기록입니다. 전체 기간 1등 번호를 유지한 회차는 "+(entry.audit.retained[index].join("·")||"없음")+", 추가한 회차는 "+(entry.audit.gained[index].join("·")||"없음")+"입니다.";
  table("shadow",["후보","7등 이상","6등 이상","5등 이상","4등 이상","3등 이상","1등 횟수"],entries.map((d,i)=>{
    const x=T.negative[i].slice(off,off+6);
    return tr([cell(short(i)),...x.slice(0,5).map(y=>cell((100*y/T.shadowCount).toFixed(3)+"%")),cell(x[5]+"회")],flag(i,pick));
  }));
  node("fair").textContent="끝자리가 모두 다른 "+n+"세트의 균등 추첨 기준은 7등 이상 "+(n*10)+"%, 6등 이상 "+n+"%입니다. 이 가정에서는 앞서 관찰한 과거 성적이 그대로 반복될 것으로 기대할 근거가 없습니다.";
  const items=T.real.filter(([r,y,a,...cases])=>{
    const d=cases[pick-1];
    return filter==="all"||filter==="top"&&a[1]===6||filter==="plus"&&d[index]>a[index]||filter==="minus"&&d[index]<a[index];
  });
  node("caption").textContent=short(pick)+"의 첫 "+n+"세트입니다. 뒤에서부터 연속으로 일치한 숫자를 녹색으로 표시합니다. 전체 기간에서 "+items.length+"회입니다.";
  table("evidence",["회차","당첨번호",...Array.from({length:n},(_,i)=>(i+1)+"세트"),"고정 A","이 후보"],items.map(([r,y,a,...cases])=>{
    const d=cases[pick-1];
    return tr([cell(r+"회"),cell('<span class="num">'+y+"</span>"),...d.slice(2,2+n).map(x=>cell(marked(x,y))),cell(grades[a[index]]),cell(grades[d[index]],d[index]>a[index]?"right":d[index]<a[index]?"down":"")]);
  }));
  node("evidence").scrollTop=0;
  table("guard",["후보","A 네 번호 동일","A 첫 두 번호 동일","첫 묶음 통과","두 묶음 통과","과거 번호 재사용"],entries.map(({audit:x},i)=>
    tr([cell(short(i)),cell(x.sameFour),cell(x.sameEarly),cell(x.firstPair),cell(x.legacyBoth),cell(x.reused.length)],flag(i,pick))));
  table("counts",["차수","계산 설정","중복 제외","대표 번호","추가 난수 중 기준 충족"],T.reviews.map(d=>tr([cell(tag(d.phase)),cell(fmt(d.tried)),cell(fmt(d.distinct)),cell(d.id),cell(d.seedPass+" / 128")])));
}
["pick","pick2"].forEach(id=>{
   node(id).innerHTML=T.reviews.map(d=>'<option value="'+d.phase+'">'+tag(d.phase)+" · "+d.method.name+"</option>").join("");
   node(id).addEventListener("change",e=>{state.pick=+e.target.value;render();});
});
document.querySelectorAll("[data-key] button").forEach(e=>e.addEventListener("click",()=>{state[e.parentElement.dataset.key]=e.dataset.v;render();}));
render();
