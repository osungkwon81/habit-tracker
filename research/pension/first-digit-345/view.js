const el=id=>document.getElementById(id);
const D=JSON.parse(el("payload").textContent);
const seq=(start,n)=>Array.from({length:n},(_,i)=>start+i);
const pct=(x,n)=>n?(x*100/n).toFixed(2)+"%":"—";
const fmt=n=>n.toLocaleString("ko-KR");
const num=n=>String(n).padStart(6,"0");
const grades=["미당첨","7등","6등","5등","4등","3등","1등 포함"];
const labels=["구분","A<br>2세트","A<br>4세트","B<br>2세트","B<br>4세트"];
const code=()=>el("method").value;
const current=()=>D.candidates[code()];
const table=(heads,rows)=>"<table><thead><tr>"+heads.map(v=>"<th scope='col'>"+v+"</th>").join("")+"</tr></thead><tbody>"+rows.map(row=>"<tr>"+row.map(v=>"<td>"+v+"</td>").join("")+"</tr>").join("")+"</tbody></table>";
const count=(rows,k,t)=>rows.reduce((n,v)=>n+Number(v[k]>=t),0);
const match=(v,t)=>{let n=0;for(let i=1;i<=6&&v%10**i===t%10**i;i++)n++;return n;};
let arm=0,slot=0;
for(const k of D.order)el("method").add(new Option(k+" · "+D.candidates[k].name,k));
for(let i=2;i<=345;i++)el("round").add(new Option(i+"회",i));
el("round").value="281";
function summary(){
    const c=current(),start=+el("span").value,n=346-start;
    const lists=c.data.flatMap(rows=>[1,2].map(j=>rows.slice(start-2).map(x=>x[j])));
    const cumulative=seq(1,6).map(i=>[i===6?"1등":(8-i)+"등 이상",...lists.map(v=>{
        const x=v.filter(t=>t>=i).length;
        return `${x}회<small>${pct(x,n)}</small>`;
    })]);
    el("grades").innerHTML=table(labels,cumulative);
    el("exact").innerHTML=table(labels,grades.map((name,i)=>[name,...lists.map(v=>v.filter(t=>t===i).length+"회")]));
    el("desc").textContent="이 규칙은 맨 앞 숫자 후보를 10 → "+c.rule.map(v=>v[4]).join(" → ")+"개로 줄입니다. A와 B의 끝 다섯 자리는 그대로입니다.";
}
function plot(){
    const c=current(),w=+el("bins").value,n=w===63?3:4,start=346-w*n;
    const panels=[["첫 2세트 · A와 B",0,1],["첫 4세트 · A",0,2],["첫 4세트 · B",1,2]];
    el("plots").innerHTML=panels.map(([title,a,j])=>{
        const bars=seq(0,n).map(i=>{
            const lo=start+i*w,rows=c.data[a].slice(lo-2,lo-2+w);
            const x=count(rows,j,6),y=count(rows,j,5);
            return `<div class="mini"><span>${lo}~${lo+w-1}회</span><div class="track"><i class="cap" style="width:${100*y/7}%"></i><i class="hit" style="width:${100*x/7}%"></i></div><b>${x}/${y}</b></div>`;
        });
        return `<div class="figure"><h3>${title}</h3>${bars.join("")}</div>`;
    }).join("");
    el("point").textContent="첫 2세트는 네 번의 기회를 모두 맞혀도 매 구간 늘어날 수 없습니다. 첫 4세트는 끝 다섯 자리가 맞은 횟수 자체가 뒤로 갈수록 많았습니다.";
}
function info(){
    const c=current(),v=c.stress;
    const data=D.order.map(k=>{
        const row=D.candidates[k],s=row.stress;
        return [`<button data-case="${k}">${k}</button><small>${row.name}</small>`,count(row.data[0],1,6)+"회",
            ...row.data.map(list=>count(list,2,6)+"회"),...[0,1].map(a=>s?pct(a===0?s.fullA:s.fullB,s.n):"미평가")];
    });
    el("cases").innerHTML=table(["규칙 번호","공통<br>2세트","A<br>4세트","B<br>4세트","A 10회<br>유지율","B 8회<br>유지율"],data);
    for(const btn of el("cases").querySelectorAll("button")){
        const k=btn.dataset.case;
        btn.closest("tr").classList.toggle("selected",k===code());
        btn.onclick=()=>{el("method").value=k;render();el("settings").scrollIntoView({block:"nearest"});};
    }
    const body=c.rule.map(([p,name,w,reverse,width],i)=>[i+1,name,w+"회",reverse?"낮은 순":"높은 순",width+"개",p]);
    const text=v?`${fmt(v.n)}가지 조건에서 첫 2세트는 4회를 ${pct(v.pair,v.n)} 유지했습니다. 첫 4세트의 평균 횟수는 A ${(v.sumA/v.n).toFixed(2)}회, B ${(v.sumB/v.n).toFixed(2)}회였습니다.`:"이 규칙은 2단계 방식의 횟수 비교용입니다.";
    el("settings").innerHTML=`<strong>${code()}번의 선택 과정</strong><p>${text}</p><div class="wrap" tabindex="0">${table(["단계","참고한 정보","기간","점수 순서","남김","세부 규칙"],body)}</div><small>단계마다 앞 단계에 남은 숫자만 다시 정렬합니다. 초기 회차에는 이용할 수 있는 이력까지만 사용했습니다.</small>`;
}
function displayRound(reset){
    const r=+el("round").value,c=current(),[group,t]=D.truth[r];
    el("prev").disabled=r<=2;el("next").disabled=r>=345;
    el("actual").innerHTML=`당첨번호 <b>${group}조 ${num(t)}</b>`;
    if(reset){
        arm=0;const row=c.data[arm][r-2];
        slot=row[0].findIndex(n=>match(n,t)===row[2]);
    }
    for(const a of [0,1]){
        const [numbers,pair,all]=c.data[a][r-2];
        const buttons=numbers.map((v,k)=>{
            const n=match(v,t),txt=num(v);
            return `<button type="button" data-slot="${k}" aria-pressed="${a===arm&&k===slot}" class="${n===6?'win':n?'partial':''}">${k+1}세트<b>${txt.slice(0,6-n)}<u>${txt.slice(6-n)}</u></b>${grades[n]}</button>`;
        });
        const area=el(a?"pathB":"pathA");
        area.innerHTML=`<h3>${"AB"[a]}<small>첫 2세트 ${grades[pair]} · 첫 4세트 ${grades[all]}</small></h3><div class="sets">${buttons.join("")}</div>`;
        for(const b of area.querySelectorAll("button"))b.onclick=()=>{arm=a;slot=+b.dataset.slot;displayRound(false);};
    }
    const [vals,,,stages]=c.data[arm][r-2],d=Math.floor(t/100000);
    el("which").textContent=`${"AB"[arm]} · ${slot+1}세트 · 당첨 맨 앞 숫자 ${d}`;
    el("flow").innerHTML=stages.map((m,i)=>{
        const digits=seq(0,10).filter(x=>(m[slot]>>x)&1);
        return `<div class="step"><small>${i===stages.length-1?"최종":(i+1)+"차 · "+digits.length+"개"}</small>${digits.map(x=>`<span class="${d===x?'in':''}">${x}</span>`).join("")}<small>${digits.includes(d)?"당첨 숫자 포함":"당첨 숫자 제외"}</small></div>`;
    }).join("");
    const missed=stages.findIndex(m=>!(m[slot]>>d&1));
    el("reason").textContent=(missed<0?"당첨 맨 앞 숫자가 끝까지 남았습니다.":(missed===stages.length-1?"최종 선택":(missed+1)+"차 압축")+"에서 당첨 맨 앞 숫자가 빠졌습니다.")+(match(vals[slot],t)<5?" 이 세트는 끝 다섯 자리가 달라 1등 기회에 해당하지 않습니다.":"");
    for(const b of el("events").querySelectorAll("button"))b.setAttribute("aria-pressed",String(+b.dataset.r===r));
    const late=el("timed");
    if(r<283){late.innerHTML="";return;}
    const trace=D.forward[arm].map((path,j)=>{
        const [id,values,two,four]=path[r-283];
        return [j?"매번 갱신":"282회 고정",id,num(values[slot]),grades[two],grades[four]];
    });
    late.innerHTML=`<details><summary>${"AB"[arm]} · 앞 구간만 보고 고른 4단계와 비교</summary><div class="wrap" tabindex="0">${table(["선정 방식","규칙 번호",(slot+1)+"세트","첫 2세트","첫 4세트"],trace)}</div><small>맨 앞자리만 시간순으로 골랐습니다. 갱신은 3등 이상 기회가 지난 다음 회차에 이뤄졌습니다.</small></details>`;
}
function change(r){el("round").value=String(r);displayRound(true);}
function render(){
    summary();plot();info();
    el("selected").textContent="현재 선택한 맨 앞자리 규칙 "+code()+"번";
    el("events").innerHTML=D.events.map(r=>{
        const result=current().data.map((list,i)=>`<span>${"AB"[i]} ${list[r-2][2]===6?'1등':grades[list[r-2][2]]}</span>`).join("");
        return `<button data-r="${r}"><b>${r}회</b>${result}</button>`;
    }).join("");
    for(const btn of el("events").querySelectorAll("button"))btn.onclick=()=>change(btn.dataset.r);
    displayRound(true);
}
el("span").onchange=summary;
el("bins").onchange=plot;
el("method").onchange=render;
el("round").onchange=()=>displayRound(true);
el("prev").onclick=()=>change(+el("round").value-1);
el("next").onclick=()=>change(+el("round").value+1);
render();
el("live").hidden=false;
