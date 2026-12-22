function extras(){
  const {k}=state,n=k==="4"?6:0;
  const x=data.firstCheck;
  g("extraFirst").textContent=fmt(x.n)+"개 설정의 중간 점검에서 첫 "+k+"세트의 7등 이상 평균은 "+fmt(x.total[n].avg)+"회, 직전 끝자리만 제외한 무작위 대조는 "+fmt(data.stats.exclude[k].all.cum[0])+"회였습니다. 후보를 늘려도 일관된 개선은 없었습니다.";
  const r=data.retail;
  table("retail",["방법","품절 전<br>원본 번호 유지율","한 번 교체 시<br>끝 5자리 보존율","교체 시점<br>번호 일치율","품절 뒤<br>기존 1등 유지"],[["legacy4","기존 간격 · 끝 4자리"],["prefer5","기존 간격 · 끝 5자리 우선"],["onlyA","A 전용 · 끝 5자리 우선"]].map(([id,title])=>{
     const row=r.result[id][k],match=r.result[id]["4"].one;
     return tr([th(title),th(fmt(row.original.retained*100)+"%"),th(fmt(row.one.kept5*100)+"%"),th(fmt(100*match.sameTiming)+"%"),th(fmt(row.one.first)+"회")],id==="onlyA"?"group":"");
  }));
  g("retries").textContent=fmt(r.seeds)+"개의 난수 시작값으로 교체를 확인했습니다. A 전용 실험은 최소 세 자리 차이 조건만 제외하고 다른 위치를 유지했습니다. 끝 다섯 자리를 유지하는 대체 번호가 모두 소진되면 끝 네 자리를 유지했습니다. 번호를 바꿔도 맞은 회차가 늘어난다는 뜻은 아닙니다.";
  const v=data.votes;
  g("voteCount").textContent="각 자리의 후보 64개를 같은 조건으로 비교한 "+fmt(v.total)+"개 난수 시작값의 2~345회 평균입니다. 구간을 고정한 방식은 63회마다 투표에 참여하는 규칙을 다시 고릅니다.";
  table("voteRows",["방법",...heads],["전체 기간 1위","전체 기간 상위 8개","3개 기간 각 8개","구간마다 투표자 고정"].map((title,i)=>
    tr([th(title),...values(v.metrics[i].slice(n,n+6).map(z=>z.avg))])));
  if(typeof additional==="function")additional();
}
