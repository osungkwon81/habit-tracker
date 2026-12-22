"""Render the complete matched-filter experiment from its frozen plan and score."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import sys

CASES = tuple(range(1,101))
SEEDS = ("sequence","replicate","third")
STAGES = ("raw","short","final")
BUDGETS = (5,10)
OFFICIAL = "https://www.dhlottery.co.kr/pt720/intro"
SEGMENTS = {"sequence":"시드 1","replicate":"시드 2","third":"시드 3","historical":"과거 단독","phone":"휴대폰 단독"}
RANKS = {6:"1등 가능(전조 가정)",5:"3등",4:"4등",3:"5등"}


def esc(value):
    return escape(str(value))


def table(caption, headers, rows, wide=False):
    head = "".join(f"<th scope='col'>{esc(x)}</th>" for x in headers)
    body = []
    for first, *cells in rows:
        body.append(f"<tr><th scope='row'>{esc(first)}</th>"+ "".join(f"<td>{esc(x)}</td>" for x in cells)+"</tr>")
    if not body:
        body.append(f"<tr><td colspan='{len(headers)}'>해당 기록 없음</td></tr>")
    return f"<div class='scroll' role='region' tabindex='0' aria-label='{esc(caption)}'><table class='{'wide' if wide else 'simple'}'><caption>{esc(caption)}</caption><thead><tr>{head}</tr></thead><tbody>"+ "".join(body)+"</tbody></table></div>"


def union_rounds(methods, arms, size, tier, stage, seeds=SEEDS):
    field = "rounds6" if tier == "6" else "rounds_bonus"
    return {r for arm in arms for seed in seeds for r in methods[str(arm)][seed+str(size)][field][stage]}


def stage_path(metric):
    return " → ".join(str(metric[s]) for s in STAGES)


def union_path(methods, arms, budget, t, seeds=SEEDS):
    return " → ".join(str(len(union_rounds(methods, arms, budget,t,s,seeds))) for s in STAGES)


def triplet(record, budget, tier):
    return " / ".join(str(record[s+str(budget)]["tiers"][tier]["final"]) for s in SEEDS)


def best_tier(methods, arms, groups):
    for n in (6,5,4,3):
        if any(methods[str(a)][g]["tiers"][str(n)]["final"] for a in arms for g in groups):
            return n
    return None


def select_events(events, arms, depth, bonus):
    result = defaultdict(set)
    for item in events:
        if item["arm"] not in arms:
            continue
        if not (item["bonus_hit"] if bonus else item["ordinary_suffix"] == depth):
            continue
        key = (item["round"], SEGMENTS[item["segment"]], item["slot"], item["number"],
               item["bonus_number"] if bonus else f"{item['group']}조 {item['official']}")
        result[key].add(item["arm"])
    return result


def render(folder):
    plan = json.loads((folder / "plan.json").read_text())
    result = json.loads((folder / "results.json").read_text())
    methods = result["methods"]
    controls = {int(k):v for k,v in plan["controls"].items()}
    all_ids = (*controls,*CASES)
    names = {**controls, **{int(k):v for k,v in plan["cases"].items()}}
    if set(names)!=set(all_ids) or set(methods)!=set(map(str,all_ids)):
        raise ValueError("100개 신규 방식·비교 기준 누락")
    names_short = {arm: f"{arm}번" for arm in CASES} | controls
    groups = [s+"10" for s in SEEDS]+["historical","phone"]
    best = best_tier(methods,CASES,groups)
    highlights = []
    tickets = result["events"]
    for arms, side in ((CASES,"신규"), (controls,"비교 기준")):
        n = best_tier(methods,arms,groups)
        for is_bonus, depth in ((False,n), (True,None)):
            for (r, s, slot, generated, drawn), matched in sorted(select_events(tickets,arms,depth,is_bonus).items()):
                choice = ", ".join(names_short[a] for a in sorted(matched))
                highlights.append([side,"보너스" if is_bonus else RANKS[depth],r,s,slot,generated,drawn,choice])
    six_event = {r for a in CASES for g in groups for r in methods[str(a)][g]["rounds6"]["final"]}
    bonus_event = {r for a in CASES for g in groups for r in methods[str(a)][g]["rounds_bonus"]["final"]}
    metrics = []
    all_levels = []
    single = []
    stages = []
    for i in all_ids:
        a = methods[str(i)]
        metrics.append([names_short[i] if i in controls else f"{i}번",names[i] if i>0 else "비교 기준",
                        *[triplet(a,k,t) for t in ("6","bonus") for k in BUDGETS]])
        all_levels.append([names_short[i],*[triplet(a,k,t) for t in ("5","4","3") for k in BUDGETS]])
        single.append([names_short[i],*[stage_path(a[s]["tiers"][t]) for s in ("historical","phone") for t in ("6","bonus")]])
        stages.append([names_short[i],*[stage_path(a[s+"10"]["tiers"][t]) for t in ("6","bonus") for s in SEEDS]])
    factors = plan["factors"]
    gate_rows = []
    for g, title in enumerate(factors["gate"]):
        arms = list(range(20*g+1,20*g+21))
        gate_rows.append([title,f"{arms[0]}~{arms[-1]}",
                         *[union_path(methods,arms,k,t) for t in ("6","bonus") for k in BUDGETS]])
    proposals = []
    for prop, title in enumerate(factors["proposal"]):
        arms = [a for a in CASES if (a-1)//5%4==prop]
        proposals.append([title,*[union_path(methods,arms,k,t) for t in ("6","bonus") for k in BUDGETS]])
    controlled = []
    for arm in (6,26,46,66,86,-999):
        a = methods[str(arm)]
        tag = "자유 균등" if arm==-999 else f"{arm}번"
        selection = "수 전체에서 균등, 발급 배치 내 동일 여섯 자리 재발급만 제외" if arm==-999 else factors["gate"][(arm-1)//20]
        controlled.append([tag,selection,stage_path(a["historical"]["tiers"]["6"]),stage_path(a["historical"]["tiers"]["bonus"]),
                           union_path(methods,[arm],10,"6"),union_path(methods,[arm],10,"bonus")])
    nom = []
    for k in BUDGETS:
        arm = result["primary_nominees"][str(k)]
        nom.append(f"최종 {k}개에서 선정 기준을 충족한 신규 방식은 {str(arm)+'번이다' if arm is not None else '없었다'}.")
    verification = result["verification"]
    vdiag = verification["diagnostics"]
    primary_tests = [m for group in result["comparison"].values() for m in group.values() if m["paired"]]
    adjusted_pass = sum(m["p_bonferroni200"]<.05 for m in primary_tests)
    panel = json.loads((folder/"panel.json").read_text())
    panel_rows = []
    for key, title in (("previous","직전 100개"), ("current","이번 100개")):
        q = panel["panels"][key]
        rank = q["final_ordinary_highest"]
        panel_rows.append([title, *[len(q["normal"][s]) for s in STAGES],
                           f"{rank}등" if rank in (1,2,3,4,5) else "일반 5등 이상 없음",
                           len(q["final_bonus_rounds"])])
    rec = panel["recovered_previously_blocked"]
    recovered = [[title, len(rec[s]), ", ".join(map(str,rec[s])) or "없음"]
                 for s,title in zip(STAGES,("원본","압축","최종"))]
    trace = json.loads((folder/"winning-trace.json").read_text())
    proof_rows = []
    for e in trace:
        old = e["previous_filter_diagnostic"] or {}
        proof_rows.append([f"{e['arm']}번", f"{e['round']}회", f"{e['group']}조 {e['official']}",
                           e["raw_position"], e["short_position"], e["slot"],
                           old.get("score_total","—"), old.get("required_score_band","—")])
    chunks = ["""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>연금복권 필터를 바꾼 100개 실험</title><style>
*{box-sizing:border-box}body{font:16px/1.65 system-ui,sans-serif;color:#233833;max-width:1400px;margin:auto;padding:clamp(.9rem,3vw,2.6rem)}h1,h2{line-height:1.3}h2{margin:2.1rem 0 .65rem}p{max-width:90ch}a{color:#006b5c}table{border-collapse:collapse;font-variant-numeric:tabular-nums;min-width:65%}caption{text-align:left;font-weight:650;color:#274a41;margin:.25rem 0}th,td{padding:.35rem .65rem;white-space:nowrap;text-align:left;border-bottom:1px solid #ccd8d3}thead{background:#eef4f0}.wide td:nth-child(2){min-width:24ch;max-width:48ch;white-space:normal}.scroll{overflow:auto;margin:1rem 0}.scroll:focus-visible{outline:2px solid #247360}details{margin:1.3rem 0}summary{color:#205344;font-weight:650;cursor:pointer}
@media print{body{font-size:8pt;max-width:none;padding:0}details>*{display:block}.scroll{overflow:visible}thead{display:table-header-group}tr{break-inside:avoid}th,td{white-space:normal;padding:.12rem}.wide td:nth-child(2){min-width:0}}
</style></head><body><main><h1>연금복권 필터를 바꾼 100개 실험</h1>""",
    "<p>157~341회 185회차에서 각 회차 이전 이력으로 원본 250개와 압축 50개를 생성했다. 점수·중복 유형 필터 5가지, 최초 제안 분포 4가지, 압축과 최종 선택 5가지를 모두 조합했다. 세 시드는 같은 추첨 이력에서 생성 난수만 바꾼 반복이다. 342·343회는 휴대폰의 추첨 전 발급 조건 28건을 별도로 재생했다. 344회는 채점하지 않았다.</p>",
    f"<p>일반 1등은 조와 여섯 자리가 모두 일치해야 한다. 새 방식의 번호는 전 조를 확보한다는 앱의 가정으로 평가했다. 보너스는 공식 보너스 번호의 여섯 자리가 일치해야 한다. 아래 수치는 과거 재생 성과다. <a href='{OFFICIAL}'>동행복권 연금복권720+ 당첨 구조</a></p>",
    "<h2>최종 번호의 최고 등수</h2>",
    f"<p>신규 100개의 일반 최고 성과는 <strong>{RANKS[best] if best else '일반 5등 이상 적중 없음'}</strong>이다. 일반 당첨 여섯 자리 일치는 {len(six_event)}회차, 보너스는 {len(bonus_event)}회차였다. 단독·최종 10개에 걸쳐 같은 회차를 한 번으로 집계했다.</p>",
    "<p>"+" ".join(nom)+f" 첫 시드의 100개 방식 × 두 발급 개수 비교에서 현재 앱 대비 보정 p값 0.05 미만은 {adjusted_pass}건이었다.</p>",
    table("최고 일반 등수와 보너스에 해당한 최종 발급",["범위","등위","회차","재생 구간","발급 순서","생성 번호","대조한 당첨번호","해당 방식"],highlights),
    table("일반 당첨 여섯 자리가 일치한 신규 방식의 번호 추적 · 생성 목록 내 위치",
          ["방식","회차","공식 조·번호","원본 250개 중","압축 50개 중","발급 순서","당시 번호 점수","기존 필수 점수 구간"],proof_rows),
    "<p>표에서 세 시드의 1~5번째 발급은 최종 5개와 최종 10개에 함께 포함된다. 6~10번째는 최종 10개에만 포함된다. 단독 재생은 각 조건에서 최종 한 개를 뽑은 결과다.</p>",
    "<h2>직전 100개 방식과의 직접 비교</h2><p>두 실험 모두 같은 185회차의 최종 10개 연속 발급을 썼다. 각 실험의 100개 방식과 세 시드 중 하나 이상에서 일치한 회차를 단계별로 한 번만 셌다.</p>",
    table("각 100개 방식의 합집합 · 185회차 중 서로 다른 적중 회차 수",["실험","일반 여섯 자리 원본","일반 여섯 자리 압축","일반 여섯 자리 최종","최종 일반 최고 성과","최종 보너스 적중 회차 수"],panel_rows),
    table("직전 공통 필터에서 막혔던 당첨 여섯 자리를 이번 실험에서 확보한 회차",["단계","회차 수","회차"],recovered),
    "<h2>필터를 바꿨을 때 원본과 최종에 남은 회차</h2>",
    "<p>화살표는 원본 → 압축 → 최종 순서다. 각 필터의 20개 방식과 세 시드가 담은 당첨번호를 회차별로 합쳐, 어느 한 방식이라도 포함한 같은 회차는 한 번만 셌다. 개별 방식으로 얻은 성과는 전체 표에서 확인할 수 있다.</p>",
    table("필터별 20개 방식 합집합 · 서로 다른 회차 수",["필터","방식 범위","일반 6자리 · 최종 5개","일반 6자리 · 최종 10개","보너스 · 최종 5개","보너스 · 최종 10개"],gate_rows),
    table("제안 분포별 25개 방식 합집합 · 서로 다른 회차 수",["제안 분포","일반 6자리 · 최종 5개","일반 6자리 · 최종 10개","보너스 · 최종 5개","보너스 · 최종 10개"],proposals),
    "<h2>같은 균등 제안에서 필터만 바꾼 다섯 방식</h2><p>6·26·46·66·86번은 여섯 자리 균등 제안과 같은 압축·선택 방식을 사용한다. 자유 균등은 앱의 추가 제외·끝자리 제약도 없앤 비교 기준이다. 단독 조건은 유형별 370건, 연속 10개는 세 시드를 합쳐 회차당 한 번만 센 값이다.</p>",
    table("균등 제안과 자유 균등 대조군",["방식","조건","단독 일반 6자리","단독 보너스","연속 10개 일반 6자리","연속 10개 보너스"],controlled),
    "<h2>100개 신규 방식과 9개 기준 전체</h2><p>각 칸은 시드 1 / 2 / 3의 적중 회차 수다. 출현형·미출현 혼합형을 교대로 뽑고 한 방식이 앞에서 뽑은 번호를 해당 방식의 다음 선택에 반영했다.</p>",
    table("일반 당첨번호와 보너스 여섯 자리 최종 적중",["방식","생성 규칙","일반 · 최종 5개","일반 · 최종 10개","보너스 · 최종 5개","보너스 · 최종 10개"],metrics,True),
    "<details><summary>연속 발급의 시드별 원본 → 압축 → 최종 10개</summary>",
    table("185회 · 두 유형의 원본 250개와 압축 50개를 각각 합쳐 평가",["방식","일반 · 시드 1","일반 · 시드 2","일반 · 시드 3","보너스 · 시드 1","보너스 · 시드 2","보너스 · 시드 3"],stages),"</details>",
    "<details><summary>단독 생성 및 실제 휴대폰 조건 재생</summary>",
    table("일반 당첨 여섯 자리·보너스 번호의 단계별 적중 건수",["방식","단독 370건 · 일반","단독 370건 · 보너스","휴대폰 28건 · 일반","휴대폰 28건 · 보너스"],single),"</details>",
    "<details><summary>일반 3~5등 이상 보조 성과</summary><p>끝 다섯·네·세 자리 이상 일치는 각각 일반 3·4·5등 이상에 해당한다. 더 긴 일치도 포함하는 누적 건수다.</p>",
    table("시드 1 / 2 / 3 · 최종 적중 회차 수",["방식","끝5 · 5개","끝5 · 10개","끝4 · 5개","끝4 · 10개","끝3 · 5개","끝3 · 10개"],all_levels),"</details>",
    f"<p>전체 {verification['rows']:,}개 기록의 발급 조건은 {verification['contexts']:,}개다. 기존 기준 {verification['verified_reference_rows']:,}개 고정 기록의 후보와 최종 번호를 대조했다. 생성·발급 미완료 기록은 {vdiag['failed_rows']:,}개였다.</p>",
    "</main></body></html>"]
    with (folder / "comparison.html").open("x") as f:
        f.write("\n".join(chunks)+"\n")


if __name__=="__main__":
    render(Path(sys.argv[1]))
