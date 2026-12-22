const $=id=>document.getElementById(id);
const D=JSON.parse($("input").textContent);
const seq=(s,n)=>Array.from({length:n},(_,i)=>i+s);
const pick=()=>$("method").value;
const current=()=>D.items[pick()];
const grade=["미당첨","7등","6등","5등","4등","3등","1등 포함"];
const scale=["7등 이상","6등 이상","5등 이상","4등 이상","3등 이상","1등"];
const code=n=>String(n).padStart(6,"0");
const pct=(x,n)=>n?(100*x/n).toFixed(2)+"%":"—";
const count=(list,k,j)=>list.reduce((s,x)=>s+Number(x[k]>=j),0);
const table=(header,rows)=>"<table><thead><tr>"+header.map(x=>"<th scope='col'>"+x+"</th>").join("")+"</tr></thead><tbody>"+rows.map(r=>"<tr>"+r.map(x=>"<td>"+x+"</td>").join("")+"</tr>").join("")+"</tbody></table>";
const match=(x,y)=>{let n=0;for(let i=1;i<=6&&x%10**i===y%10**i;i++)n++;return n;};
for(const k of D.order)$("method").add(new Option(k+" · "+D.items[k].name,k));
for(let i=1;i<=6;i++)$("grade").add(new Option(scale[i-1],i));
$("grade").value="6";
function part(){
    const test=$("period").value==="test",start=test?283:Number($("period").value);
    return {start,test,old:D.base.slice(start-2),now:test?current()["282"]:current()["345"].slice(start-2)};
}
function heading(){
    const {start,test,old,now}=part();
    const header=["최고 등수","A<br>2세트","후보<br>2세트","A<br>4세트","후보<br>4세트"];
    const desc=(x,y)=>{
        const diff=y-x;
        const detail=diff===0?"동일":(diff>0?"+":"")+diff+"회";
        return [x+"회",`${y}회<small class="${diff>0?'plus':diff<0?'minus':''}">${detail}</small>`];
    };
    $("caption").textContent=`${pick()}번 · ${start}~345회, 총 ${old.length}회 · ${test?"282회까지만 보고 세부 규칙을 정한 뒤 그대로 적용했습니다.":"345회까지 성적을 보고 고른 과거 기록입니다."}`;
    $("rates").innerHTML=table(header,scale.map((name,t)=>[name,...[4,5].flatMap(k=>desc(count(old,k,t+1),count(now,k,t+1)))]));
    $("plain").innerHTML=table(header,grade.map((name,t)=>[name,...[4,5].flatMap(k=>desc(old.filter(x=>x[k]===t).length,now.filter(x=>x[k]===t).length))]));
    const up=now.filter((x,i)=>x[5]>old[i][5]).length,down=now.filter((x,i)=>x[5]<old[i][5]).length;
    const add=now.filter((x,i)=>x[5]===6&&old[i][5]!==6).length,lose=now.filter((x,i)=>x[5]!==6&&old[i][5]===6).length;
    $("delta").innerHTML=`첫 4세트에서 <span class="plus">${up}회 상승</span> · ${old.length-up-down}회 유지 · <span class="${down?'minus':''}">${down}회 하락</span>했습니다. 1등은 새로 ${add}회 추가됐고, 기존 기록 중 ${lose}회를 놓쳤습니다.`;
}
function plot(){
    const w=+$("size").value,k=+$("scope").value,t=+$("grade").value,n=w===63?3:4,first=346-w*n;
    const all=seq(0,n).map(i=>{
        const lo=first+w*i;
        return [lo,D.base.slice(lo-2,lo-2+w),current()["345"].slice(lo-2,lo-2+w)];
    });
    const height=Math.max(1,...all.flatMap(([r,a,b])=>[count(a,k,t),count(b,k,t)]));
    $("bars").style.gridTemplateColumns="repeat("+n+",1fr)";
    $("bars").innerHTML=all.map(([r,a,b])=>{
        const x=count(a,k,t),y=count(b,k,t);
        return `<div class="barcol"><div class="bar"><div class="base">${x}<i style="height:${x/height*72}px"></i></div><div class="new"><b>${y}</b><i style="height:${y/height*72}px"></i></div></div><span>${r}~${r+w-1}회</span><small>A ${x} · 후보 ${y}</small></div>`;
    }).join("");
    const trend=all.map(([r,a,b])=>count(b,k,t));
    const asc=trend.every((v,i)=>!i||v>trend[i-1]);
    $("currentTrend").innerHTML=`${pick()}번의 ${scale[t-1]} 횟수는 <b>${trend.join(" → ")}회</b>입니다. ${asc?"모든 구간에서 증가했습니다.":"구간마다 계속 증가하지는 않았습니다."}`;
    $("trendTable").innerHTML=table(["기간",...scale],all.map(([r,a,b])=>[r+"~"+(r+w-1)+"회",...seq(1,6).map(j=>count(b,k,j)+"회")]));
}
function choices(){
    const rows=D.order.map(k=>{
        const c=D.items[k],v=c["345"],ch=c.changes;
        return [`<button data-id="${k}">${k}</button><small>${c.name}</small>`,...seq(2,5).map(t=>count(v,5,t)),ch[1],ch[2]];
    });
    $("choices").innerHTML=table(["후보 번호","6등 이상","5등 이상","4등 이상","3등 이상","1등","상승","하락"],[["기존 A",37,13,10,10,10,"—","—"],...rows]);
    for(const btn of $("choices").querySelectorAll("button")){
        const k=btn.dataset.id;btn.closest("tr").classList.toggle("current",k===pick());
        btn.onclick=()=>{$("method").value=k;render();$("chosen").scrollIntoView({block:"nearest"});};
    }
    const c=current(),[edits,up,down,retained,added,lost]=c.changes;
    $("chosen").innerHTML=`<strong>${pick()}번</strong>은 A의 1,376개 번호 중 ${edits.toLocaleString("ko-KR")}개를 바꿨습니다. 기존 1등 10회 중 ${retained}회를 지키고 ${added}회를 추가했습니다.`;
    if(c.shifts){
        const order=[...c.shifts,[0,57,26,20,18,16]].sort((a,b)=>a[0]-b[0]);
        const data=order.map(([shift,...v])=>[shift===0?"선정 기준":Math.abs(shift)+"회 "+(shift<0?"짧게":"길게"),...v]);
        $("robust").innerHTML="<b>관찰 기간만 바꿔 본 결과</b>"+
            "<p>규칙은 그대로 두고 아홉 가지 기간을 함께 옮기자 첫 4세트의 1등이 16회에서 9~13회로 줄었습니다. 이 방식은 점수 동률일 때 교체하지 않습니다.</p>"+
            '<div class="wrap" tabindex="0">'+table(["기간 조정",...scale.slice(1)],data)+'</div>';
        return;
    }
    const a=c.s0,b=c.s1;
    $("robust").innerHTML=`<b>조금 바꿔도 다섯 지표가 모두 증가한 경우</b>
    <p>동점 처리만 변경할 때 ${a.up}/${a.n}가지, 분석 기간도 바꿀 때 <strong>${b.up}/${b.n}가지 (${pct(b.up,b.n)})</strong>였습니다.</p>
    <p class="note">규칙을 고정한 뒤 64개 동점 처리 순서와 모든 관찰 기간을 동시에 ±1~4회 옮긴 8가지 설정을 조합했습니다. 첫 4세트의 1등은 ${b.low}~${b.high}회였습니다. 동일한 회차를 다시 계산한 결과로 다음 추첨의 확률을 뜻하지 않습니다.</p>
    ${c.members?`<details><summary>각 세트에 사용한 세부 설정 번호</summary><div class="wrap">${table(["1세트","2세트","3세트","4세트"],[c.members])}</div></details>`:""}`;
}
function tickets(record,target,title){
    const buttons=record.slice(0,4).map((v,i)=>{
        const text=code(v),n=match(v,target);
        return `<div class="ticket ${n===6?'first':n?'hit':''}"><span>${i+1}세트</span><b>${text.slice(0,6-n)}<u>${text.slice(6-n)}</u></b><span>${grade[n]}</span></div>`;
    }).join("");
    return `<h3>${title}<small>첫 2세트 ${grade[record[4]]} · 첫 4세트 ${grade[record[5]]}</small></h3><div class="issued">${buttons}</div>`;
}
function showDraw(){
    const {start,test,old,now}=part(),r=+$("draw").value;
    if(!r)return;
    const idx=r-start,[g,t]=D.truth[r-2],slot=D.slot[r-2],before=old[idx],after=now[idx];
    $("winning").textContent=`당첨 ${g}조 ${code(t)}`;
    $("before").innerHTML=tickets(before,t,"기준 A");
    $("after").innerHTML=tickets(after,t,pick()+"번");
    $("back").disabled=$("draw").selectedIndex<1;
    $("next").disabled=$("draw").selectedIndex===$("draw").options.length-1;
    for(const btn of $("pickList").querySelectorAll("button"))btn.setAttribute("aria-pressed",String(+btn.dataset.r===r));
    $("why").textContent=slot?`${slot}세트가 끝자리와 일치합니다. ${grade[before[5]]} → ${grade[after[5]]}. ${slot>2?"첫 2세트에는 포함되지 않습니다.":"첫 2세트에도 포함됩니다."}`:"네 세트 모두 끝자리가 달라 두 방식의 결과가 같습니다.";
}
function drawList(){
    const {start,test,old,now}=part(),mode=$("filter").value,entries=[];
    $("active").textContent=pick()+"번 · "+(test?"282회까지 선정":"345회까지 선정")+" · "+start+"~345회";
    for(let i=0;i<now.length;i++){
        const a=old[i][5],b=now[i][5];
        if(mode==="all"||mode==="added"&&b===6&&a<6||mode==="lost"&&b<6&&a===6||mode==="up"&&b>a||mode==="down"&&b<a)entries.push(start+i);
    }
    $("roundView").hidden=entries.length===0;
    $("pickList").innerHTML=entries.length===0?"조건에 맞는 회차가 없습니다.":entries.length<=40?entries.map(r=>`<button data-r="${r}">${r}회</button>`).join(""):entries.length+"개 회차";
    $("draw").replaceChildren(...entries.map(r=>new Option(r+"회",r)));
    for(const b of $("pickList").querySelectorAll("button"))b.onclick=()=>{$("draw").value=b.dataset.r;showDraw();};
    if(entries.length)showDraw();
}
function resetList(){
    const {old,now}=part();
    $("filter").value=now.some((r,i)=>r[5]===6&&old[i][5]<6)?"added":now.some((r,i)=>r[5]<old[i][5])?"down":"all";
    drawList();
}
function render(){heading();plot();choices();resetList();}
$("method").onchange=render;
$("period").onchange=()=>{heading();resetList();};
for(const id of ["grade","scope","size"])$(id).onchange=plot;
$("filter").onchange=drawList;
$("draw").onchange=showDraw;
$("next").onclick=()=>{$("draw").selectedIndex++;showDraw();};
$("back").onclick=()=>{$("draw").selectedIndex--;showDraw();};
render();
$("interactive").hidden=false;
