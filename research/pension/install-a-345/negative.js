function additional(){
  const m=data.virtual,start=state.k==="4"?6:0;
  const n=start?4:2;
  const rate=x=>100*x/m.draws;
  const pct=x=>rate(x).toFixed(3)+"%";
  g("futureText").textContent="실제 282회까지를 시작점으로, 무작위로 만든 63회를 "+fmt(m.blocks)+"번 반복했습니다. 총 "+fmt(m.draws)+"번의 가상 추첨입니다. 283~345회의 실제 결과 및 위 표와 합산하지 않습니다. 같은 회차에 끝자리가 서로 다른 "+n+"개면 균등 추첨에서 7등 이상 기준값은 "+(n*10)+"%입니다.";
  table("futureRows",["방법","7등 이상","6등 이상","5등 이상","4등 이상","3등 이상","1등 횟수"],["고정 A","매회 1위","구간별 투표 고정","균등 무작위"].map((t,i)=>
     tr([th(t),...m.counts[i].slice(start,start+5).map(v=>th(pct(v))),th(fmt(m.counts[i][start+5])+"회")],i===0?"group":"")));
  g("virtualNote").textContent="각 가상 구간의 첫 회차와 끝 회차에서 A의 2+2 발급을 다시 계산한 "+fmt(m.split)+"건도 번호와 순서가 모두 일치했습니다. 1등 횟수는 매우 드문 사건의 모의 기록입니다. 실제 미래 성적을 예측한 값은 아닙니다.";
}
