const $=id=>document.getElementById(id);
const D=JSON.parse($("input").textContent);
const percent=(n,d)=>d?(100*n/d).toFixed(2)+"%":"—";
const fmt=n=>n.toLocaleString("ko-KR");
const pad=n=>String(n).padStart(5,"0");
const table=(header,rows)=>"<table><thead><tr>"+header.map(v=>"<th scope='col'>"+v+"</th>").join("")+"</tr></thead><tbody>"+rows.map(row=>"<tr>"+row.map(cell=>"<td>"+cell+"</td>").join("")+"</tr>").join("")+"</tbody></table>";
const grade=["미당첨","7등","6등","5등","4등","3등 이상"];
const count=(rows,k,t)=>rows.reduce((a,r)=>a+(r[k]>=t?1:0),0);
const record=()=>D.cases[$("method").value];
const seq=(k,n)=>Array.from({length:n},(_,i)=>i+k);
let slot=0;
for(const k of D.order)$("method").add(new Option(k+" · "+D.cases[k].title,k));
for(let i=2;i<=345;i++)$("roundSelect").add(new Option(i+"회",i));
function summary(){
    const start=Number($("period").value), rows=record().data.slice(start-2),n=rows.length;
    const header=["등수","첫 2세트","첫 4세트","추가 적중"];
    const totals=[1,2,3,4,5].map(t=>[count(rows,1,t),count(rows,2,t)]);
    $("grade").innerHTML=table(header,totals.map(([x,y],i)=>[(7-i)+"등 이상",...[x,y].map(h=>`${h}회<small>${percent(h,n)}</small>`),"+"+(y-x)+"회"]));
    $("denom").textContent=`${n}회 중 한 세트 이상 맞힌 회차 수입니다. 상위 등수가 포함되므로 행을 더하지 않습니다. 첫 4세트에는 첫 2세트가 포함됩니다.`;
    $("exact").innerHTML=table(header,grade.map((g,t)=>{
        const [x,y]=[1,2].map(k=>rows.filter(v=>v[k]===t).length);
        return [g,x+"회",y+"회", (y>x?"+":"")+(y-x)+"회"];
    }));
}
function plot(){
    const w=Number($("split").value),n=w===63?3:4,first=346-w*n;
    const data=seq(0,n).map(i=>record().data.slice(first-2+i*w,first-2+(i+1)*w));
    const lists=[1,2].map(k=>data.map(v=>[count(v,k,4),count(v,k,5)]));
    $("plots").innerHTML=lists.map((arr,k)=>`<div class="figure"><h3>첫 ${2+2*k}세트</h3><div class="chart">${arr.map(([opp,hit],i)=>`<div class="pillar"><div class="plot"><b>${hit} / ${opp}회</b><div class="bar" style="height:${opp*14}px"><div class="fill" style="height:${hit*14}px"></div></div></div><small>${first+i*w}~${first+i*w+w-1}회</small><b>${hit}회 적중</b></div>`).join("")}</div></div>`).join("");
    const flow=(k,j)=>lists[k].map(v=>v[j]).join(" → ");
    $("trendText").innerHTML=`첫 4세트의 기회가 ${flow(1,0)}회였고, 3등 이상은 <b>${flow(1,1)}회</b>였습니다. 첫 2세트의 기회는 ${flow(0,0)}회여서 전부 맞혀도 모든 구간에서 연속 증가할 수 없습니다. 끝 네 자리가 맞는 기회 자체가 후반에 많았습니다.`;
}
function compare(){
    $("cases").innerHTML=table(["실험 번호","2세트<br>3등 이상","4세트<br>3등 이상","8회 이상<br>유지율","10회<br>유지율","변경 후 평균<br>2세트 / 4세트"],D.order.map(k=>{
        const row=D.cases[k],s=row.var;
        return [`<button data-id="${k}">${k}</button><small>${row.title}</small>`,count(row.data,1,5)+"회",count(row.data,2,5)+"회",percent(s.both8,s.n),s.both10===undefined?"해당 없음":percent(s.both10,s.n),(s.sum2/s.n).toFixed(2)+" / "+(s.sum4/s.n).toFixed(2)+"회"];
    }));
    for(const button of $("cases").querySelectorAll("button")){
        const k=button.dataset.id;
        button.closest("tr").classList.toggle("current",k===$("method").value);
        button.onclick=()=>{$("method").value=k;render();$("info").scrollIntoView({block:"nearest"});};
    }
    const v=record().var,config=record().config,flow=config.length===4?"10 → 6 → 4 → 2 → 1":"10 → "+[record().data[0][3][0][0],record().data[0][3][1][0]].map(x=>x.toString(2).split("1").length-1).join(" → ")+" → 1";
    const k=$("method").value;
    $("methodInfo").innerHTML=`<b>${k}번</b>은 만의 자리 후보를 ${flow}개로 줄입니다.`;
    $("info").innerHTML=`<strong>${k}번 · ${flow}개</strong>
    <p>조건을 바꾼 ${fmt(v.n)}가지에서 첫 2세트는 ${v.lo2===v.hi2?v.lo2:v.lo2+"~"+v.hi2}회, 첫 4세트는 ${v.lo4===v.hi4?v.lo4:v.lo4+"~"+v.hi4}회를 맞혔습니다. 8회 이상과 나머지 조건을 함께 지킨 경우는 ${fmt(v.both8)}가지입니다.</p>
    <details><summary>이 방식이 숫자를 고르는 순서</summary>
    <div class="wrap" tabindex="0">${table(["단계","참고한 정보","기간","점수 순서","규칙 번호"],config.map(([name,n,m,reverse,id],i)=>[i+1,name,n+"회",reverse?"낮은 순":"높은 순",id]))}</div>
    <p class="note">모든 단계가 같은 과거 이력을 보고, 앞 단계에 남은 숫자만 다시 정렬합니다. 이력이 짧을 때는 있는 회차까지만 참고합니다.</p>
    </details>`;
}
function roundInfo(reset){
    const r=Number($("roundSelect").value),[sets,a,b,stages]=record().data[r-2],target=D.win[r];
    $("prev").disabled=r===2;$("next").disabled=r===345;
    $("win").innerHTML="당첨 끝 다섯 자리 <strong>"+pad(target)+"</strong>";
    const match=num=>{let n=0;for(let i=1;i<=5&&num%10**i===target%10**i;i++)n++;return n;};
    const scores=sets.map(match);
    if(reset)slot=scores.indexOf(b);
    $("sets").innerHTML=sets.map((num,j)=>{
        const txt=pad(num),n=scores[j];
        return `<div class="${j===slot?'chosen ':''}${n===5?'win':n>0?'seven':''}"><button data-slot="${j}" aria-pressed="${j===slot}">${j+1}세트<b>${txt.slice(0,5-n)}<u>${txt.slice(5-n)}</u></b>${grade[n]}</button></div>`;
    }).join("");
    for(const btn of $("sets").querySelectorAll("button"))btn.onclick=()=>{slot=Number(btn.dataset.slot);roundInfo(false);};
    $("line").innerHTML=`<b>첫 2세트</b> ${grade[a]}　 <b>첫 4세트</b> ${grade[b]}`;
    const digit=Math.floor(target/10000),masks=[...stages.map(v=>v[slot]),1<<Math.floor(sets[slot]/10000)];
    const index=masks.findIndex(x=>(x>>digit&1)===0);
    $("flow").innerHTML=masks.map((m,i)=>{
        const arr=seq(0,10).filter(x=>m>>x&1);
        return `<div><small>${i===masks.length-1?"최종 발급":(i+1)+"차 · "+arr.length+"개"}</small>${arr.map(x=>`<span class="${digit===x?'ok':''}">${x}</span>`).join("")}<small>${(m>>digit)&1?"당첨 숫자 포함":"당첨 숫자 제외"}</small></div>`;
    }).join("");
    $("survive").textContent=`${slot+1}세트 · 당첨 만의 자리 ${digit}은 `+(index<0?"끝까지 남았습니다.":(index===masks.length-1?"최종 선택":(index+1)+"차 압축")+"에서 빠졌습니다.")+(scores[slot]<4?" 이 세트는 끝 네 자리가 달라 3등 이상 기회에서 제외됐습니다.":"");
    for(const b of $("chances").querySelectorAll("button"))b.setAttribute("aria-pressed",String(Number(b.dataset.round)===r));
}
function changeRound(r){$("roundSelect").value=String(r);roundInfo(true);}
function render(){
    summary();plot();compare();
    $("choiceLabel").textContent=$("method").value+"번 · "+record().title;
    $("chances").innerHTML=D.opps.map((r,i)=>{
        const won=record().data[r-2][2]===5;
        return `<button class="${won?"won":""}" data-round="${r}"><b>${r}회</b><small>${D.slots[i]}세트</small><small>${won?"3등 이상":"4등"}</small></button>`;
    }).join("");
    for(const b of $("chances").querySelectorAll("button"))b.onclick=()=>changeRound(b.dataset.round);
    roundInfo(true);
}
$("roundSelect").onchange=()=>roundInfo(true);
$("prev").onclick=()=>changeRound(Number($("roundSelect").value)-1);
$("next").onclick=()=>changeRound(Number($("roundSelect").value)+1);
$("method").onchange=render;
$("period").onchange=summary;
$("split").onchange=plot;
$("roundSelect").value="304";
render();
$("interactive").hidden=false;
