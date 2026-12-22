const state={count:"f",mode:"model",grade:"atleast"};
const node=id=>document.getElementById(id);
const fmt=x=>x.toLocaleString("ko-KR");
const grades=["미당첨","7등","6등","5등","4등","3등","1등"];
const col=[7,6,5,4,3,1];
const arms=[3,4,5];
const summary=n=>report.summary[n];
const group=(n,k)=>summary(n).groups[k];
const cell=(s,cls="")=>'<td class="'+cls+'">'+s+'</td>';
const row=(cells,cls="")=>'<tr class="'+cls+'">'+cells.join("")+'</tr>';
const table=(id,heads,body)=>node(id).innerHTML='<table><thead><tr>'+heads.map(h=>'<th scope="col">'+h+'</th>').join("")+'</tr></thead><tbody>'+body.join("")+'</tbody></table>';
function mark(x,y){
  let i=6;
  while(i&&x[i-1]===y[i-1])i--;
  return '<span class="mono">'+x.slice(0,i)+'<b>'+x.slice(i)+'</b></span>';
}
function render(){
  document.querySelectorAll("[data-opt] button").forEach(e=>e.setAttribute("aria-pressed",e.dataset.val===state[e.parentElement.dataset.opt]));
  const c=state.count,large=c==="f",first=large?4:2,offset=large?6:0;
  const retro=["best","randomBest"].includes(state.mode);
  const selected=report.rows.filter(x=>x.key==="A"||x.key===state.mode);
  const a=selected[0],all=a[c][5],exact=state.grade==="exact";
  const desc=selected.slice(1).map(x=>x.n+"자리 고정 "+x[c][5]+"회").join(" · ");
  node("take").className="callout"+(retro?" warn":"");
  node("take").innerHTML="<b>"+selected[1].title+" · 첫 "+first+"세트에서 1등 "+all+"회 중 남은 횟수</b><br>"+desc+
    (retro?"<br>후반 결과를 보고 고른 기록입니다. 사전에 선택한 성적으로 해석할 수 없습니다.":"<br>282회까지의 기록으로 고른 후보들입니다.");
  node("title").textContent="첫 "+first+"세트 중 가장 높은 등수";
  const heads=col.map(g=>g+"등"+(!exact&&g!==1?" 이상":""));
  table("main",["고정 범위",...heads],selected.map(x=>row([
    cell((x.n?"끝 "+x.n+"자리":"기준 A")+(x.n?"<small>"+x.id+"번</small>":"")),
    ...x[(exact?"single_":"")+c].map((y,j)=>cell(y,!y?"dim":j===5?"hit":""))
  ],x.n?"":"a")));
  node("basis").textContent=(exact?"각 회차를 최고 등수 한 칸에만 셌습니다. 미당첨은 모두 "+(63-a[c][0])+"회입니다.":"예를 들어 1등 한 번은 7등 이상부터 1등까지 모든 칸에 포함됩니다. 각 열을 더하지 않습니다.")+" 후반 총 63회 기준입니다.";
  table("paths",["고정 범위","앞자리 생성 방식","훈련 1등 / 252회","후반 1등 / 63회"],selected.map(x=>row([
    cell(x.n?"끝 "+x.n+"자리":"기준 A"),cell(x.method),cell(x.train[offset+5]+"회"),cell(x[c][5]+"회")
  ])));
  const timeline=report.opportunities.filter(([r,k])=>k<=first);
  table("timeline",["회차 · 순서","당첨번호와 A","끝 3자리","끝 4자리","끝 5자리"],timeline.map(([r,k])=>{
    const t=r-283,y=a.draws[t].actual;
    return row([cell(r+"회 · "+k+"번째"),cell('<span class="mono">'+y+'</span>'),...selected.slice(1).map(x=>{
      const d=x.draws[t],pred=d.tickets[k-1];
      return cell(mark(pred,y)+"<br><small>"+grades[d[large?"four":"pair"]]+"</small>");
    })]);
  }));
  node("randomtext").textContent="첫 "+first+"세트에서 A의 끝 3자리 이상이 맞은 "+all+"회만 앞자리로 1등을 만들 기회가 있었습니다.";
  table("mean",["고정 범위","상위 100개 평균","전체 규칙 평균","무작위 평균","균등 추출 기댓값"],arms.map(n=>row([
    cell("끝 "+n+"자리"),...["top100","model","control"].map(k=>{
      const g=group(n,k);return cell((g.sums[offset+5]/g.count).toFixed(4)+"회");
    }),cell((all/10**(6-n)).toFixed(4)+"회")
  ])));
  const key=large?"ties":"pairties";
  table("many",["고정 범위","비교 규칙 수","기존 "+all+"회 전부 유지","무작위 대조 수","무작위 전부 유지"],arms.map(n=>row([
    cell("끝 "+n+"자리"),cell(fmt(group(n,"model").count)),cell(fmt(group(n,"model")[key])),
    cell(fmt(group(n,"control").count)),cell(fmt(group(n,"control")[key]))
  ])));
  const t=summary(5);
  node("combo").textContent="첫 4세트에서 끝 5자리를 고정하면 1등 기회 5회의 맨 앞 숫자 조합은 10만 가지입니다. 무작위 대조를 뺀 후보들이 이 중 "+fmt(t.distinct)+"가지("+ (100*t.distinct/t.possible).toFixed(2)+"%)를 냈습니다. 이렇게 많이 비교하면 우연히 5회를 모두 맞히는 조합도 나올 수 있습니다.";
  const body=[];
  arms.forEach(n=>Object.entries(summary(n).families).forEach(([id,f])=>{
    body.push(row([cell(n+"자리"),cell(methods[id]),cell(f.id),...f.v.slice(offset,offset+6).map((y,j)=>cell(y,!y?"dim":j===5?"hit":""))]));
  }));
  table("family",["고정","생성 방식","대표 번호",...col.map(g=>g+"등"+(g===1?"":" 이상"))],body);
  node("log").textContent="세 조건의 중복 제거 후 비교 규칙은 총 "+fmt(arms.reduce((s,n)=>s+group(n,"model").count,0))+"개, 무작위 대조는 총 "+fmt(arms.reduce((s,n)=>s+group(n,"control").count,0))+"개입니다. 조건별 탐색 중 반복 계산은 후보 수에 더하지 않았습니다.";
}
document.querySelectorAll("[data-opt] button").forEach(e=>e.addEventListener("click",()=>{state[e.parentElement.dataset.opt]=e.dataset.val;render();}));
render();
