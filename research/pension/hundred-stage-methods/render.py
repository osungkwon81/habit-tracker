"""Render the 100-case pension replay with six-digit agreement as the primary endpoint."""
import json
from html import escape
from pathlib import Path
import sys


CASES = tuple(range(1, 101))
CONTROLS = (0, -8, -17, -14, -12, -1)
SEEDS = ("sequence", "replicate", "third")
SIZES = (5, 10)
OFFICIAL = "https://www.dhlottery.co.kr/pt720/intro"


def esc(value):
    return escape(str(value), quote=True)


def table(caption, columns, rows, css=""):
    headings = "".join(f"<th scope='col'>{esc(col)}</th>" for col in columns)
    entries = []
    for first, *rest in rows:
        cells = "".join(f"<td>{esc(x)}</td>" for x in rest)
        entries.append(f"<tr><th scope='row'>{esc(first)}</th>{cells}</tr>")
    return (f"<div class='scroll {css}' tabindex='0' role='region' aria-label='{esc(caption)}'>"
            f"<table><caption>{esc(caption)}</caption><thead><tr>{headings}</tr></thead>"
            f"<tbody>{''.join(entries)}</tbody></table></div>")


def label(i):
    return {0: "현재 앱", -8: "이전 8번", -17: "이전 17번", -14: "이전 14번",
            -12: "이전 12번", -1: "끝 세 자리 250종"}.get(i, f"{i}번")


def load(path):
    return json.loads(path.read_text())


def final_triplet(m, size, tier):
    return " / ".join(str(m[f"{seed}{size}"]["tiers"][str(tier)]["final"]) for seed in SEEDS)


def funnel(metric):
    return " → ".join(str(metric[k]) for k in ("raw", "short", "final"))


def unique_rounds(metrics, size, seed):
    return [len({r for i in CASES for r in metrics[str(i)][f"{seed}{size}"]["rounds6"][stage]})
            for stage in ("raw", "short", "final")]


def render(folder):
    plan = load(folder / "plan.json")
    data = load(folder / "jackpot.json")
    lower = load(folder / "results.json")
    ids = (*CONTROLS, *CASES)
    names = {int(i): value for i, value in plan["cases"].items()}
    if set(names) != set(CASES):
        raise ValueError("1~100번 생성 방식 설명 누락")
    names.update({int(i): value for i, value in plan["controls"].items()})
    m = data["methods"]
    if {int(i) for i in m} != set(ids):
        raise ValueError("신규 100개 또는 기준 6개 방식 누락")
    primary, near, stages, controls = [], [], [], []
    for i in ids:
        arm = m[str(i)]
        row = [label(i), names[i], final_triplet(arm, 5, 6), final_triplet(arm, 10, 6),
               funnel(arm["historical"]["tiers"]["6"]), funnel(arm["phone"]["tiers"]["6"])]
        primary.append(row)
        near.append([label(i), *[final_triplet(arm, size, tier) for tier in (5, 4, 3) for size in SIZES]])
        stages.append([label(i), *[funnel(arm[f"{seed}{size}"]["tiers"]["6"])
                                    for seed in SEEDS for size in SIZES]])
        if i in CONTROLS:
            controls.append([row[0], row[2], row[3]])
    nominees = []
    for size in SIZES:
        nominee = data["primary_nominees"][str(size)]
        if nominee is None:
            nominees.append(f"<li>최종 {size}개에서는 여섯 자리 적중으로 선정할 후보가 없었다.</li>")
        else:
            arm = m[str(nominee)]
            nominees.append(f"<li>최종 {size}개의 여섯 자리 기준 후보는 {esc(label(int(nominee)))}다. "
                            f"전체 185회차의 시드 1·2·3 적중은 {final_triplet(arm,size,6)}회였다.</li>")
    unions = []
    six_events = []
    for j, seed in enumerate(SEEDS, 1):
        rows = {i: m[str(i)][f"{seed}10"]["rounds6"] for i in CASES}
        for r in sorted({r for arm in rows.values() for r in arm["raw"]}):
            surviving = [[i for i, arm in rows.items() if r in arm[stage]] for stage in ("raw","short","final")]
            six_events.append([r, j, len(surviving[0]), ", ".join(map(str, surviving[1])) or "없음",
                               ", ".join(map(str, surviving[2])) or "없음"])
    for size in SIZES:
        for j, seed in enumerate(SEEDS, 1):
            u = unique_rounds(m, size, seed)
            hit_arms = sum(m[str(i)][f"{seed}{size}"]["tiers"]["6"]["final"] > 0 for i in CASES)
            unions.append([f"최종 {size}개", j, *u, hit_arms])
    secondary = []
    for size in SIZES:
        nominee = lower["nominees"][str(size)]
        if nominee is not None:
            arm = m[str(nominee)]
            secondary.append([f"최종 {size}개", label(int(nominee)), final_triplet(arm,size,3), final_triplet(arm,size,6)])
    purchases = data["purchases"]
    actual = [
        ["구매 기록", purchases["total_rows"]],
        ["회차 또는 번호가 없어 채점할 수 없는 기록", purchases["missing_round_or_number"]],
        ["추첨 대기", purchases["pending_rows"]],
        ["여섯 자리 대조를 마친 기록", purchases["scored_rows"]],
        ["대조한 서로 다른 추첨 회차", purchases["independent_rounds"]],
        ["일반 당첨번호 여섯 자리 전체 일치", purchases["six_digit_hits"]],
        ["그중 구매 조 정보로 확인된 1등", purchases["group_confirmed_first_prizes"]],
        ["그중 구매 조 확인이 필요한 기록", purchases["group_unknown_among_six_hits"]],
    ]
    groups_note = ("구매 조가 있는 건은 당첨 조와 함께 비교했다." if purchases["group_field_available"]
                   else "휴대폰 구매 표에 구매 조 필드가 없어 여섯 자리가 맞으면 구매 조를 별도로 확인해야 한다.")
    counts = lower["verification"]
    gate = load(folder / "eligibility.json")
    g = gate["counts"]
    excluded = [["점수 구간만 미충족", g["blocked_only_score"]],
                ["숫자 중복 유형만 미충족", g["blocked_only_duplicate"]],
                ["점수 구간과 숫자 중복 유형 모두 미충족", g["blocked_score_and_duplicate"]],
                ["공통 필수 조건 통과", g["all_pass"]]]
    comparisons = []
    for size in SIZES:
        stats = data["comparison"][str(size)]
        vals = [stats[str(i)]["p_bonferroni200"] for i in CASES]
        valid = [p for p in vals if p is not None]
        comparisons.append([f"최종 {size}개", len(valid), min(valid) if valid else "—",
                            sum(p < .05 for p in valid)])
    content = ["""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>연금복권 100개 방식 · 1등 번호 추적</title>
<style>
*{box-sizing:border-box}body{font:16px/1.65 system-ui,sans-serif;color:#182f2a;max-width:1240px;margin:auto;padding:clamp(15px,3vw,40px)}h1,h2{line-height:1.35}h2{margin:2.2rem 0 .55rem}p{max-width:84ch}a{color:#005d52}.scroll{margin:.7rem 0 1.25rem;overflow:auto}table{border-collapse:collapse;font-variant-numeric:tabular-nums;min-width:65%}caption{text-align:left;font-weight:650;padding:.25rem 0;color:#215247}td,th{padding:.38rem .65rem;text-align:left;border-bottom:1px solid #d8e1dd;white-space:nowrap}thead{background:#edf4f1}tbody th{font-weight:550}.rules td:nth-child(2){white-space:normal;min-width:20em;max-width:35em}.scroll:focus{outline:2px solid #207563}summary{cursor:pointer;color:#14564c;font-weight:650}details{margin:1rem 0}ul{padding-left:1.4rem}@media print{body{padding:0;font-size:8pt}.scroll{overflow:visible}td,th{padding:.16rem;white-space:normal}.rules td:nth-child(2){min-width:0}tr{break-inside:avoid}thead{display:table-header-group}}
</style></head><body><main><h1>연금복권 100개 방식의 1등 번호 추적</h1>""",
    "<p>추첨 전까지 알 수 있었던 자료로 157~341회 185회차를 재생했다. 원본 생성 5가지 × 압축 5가지 × 최종 선택 4가지의 조합 100개와 기존 6개 방식을 비교했다. 세 시드는 같은 추첨 이력에서 생성 난수만 바꾼 결과다.</p>",
    f"<p>1등은 조와 여섯 자리 번호가 모두 일치해야 한다. 낱장 1개의 1등 확률은 500만분의 1이다. 이 실험은 서로 다른 여섯 자리 번호마다 1~5조를 모두 확보한다고 가정해, 여섯 자리 전체 일치를 1등 가능 지표로 쓴다. 최종 번호 5개는 전조 25매, 10개는 전조 50매에 해당한다. 균등 추첨에서 동일한 수의 서로 다른 조·번호를 확보하면 이론상 1등 확률은 같다. <a href='{OFFICIAL}'>동행복권 연금복권720+ 당첨구조</a></p>",
    "<h2>최종 발급 결과</h2><ul>"+"".join(nominees)+"</ul>",
    table("기준 방식의 185회차 여섯 자리 적중", ["방식","최종 5개 · 시드 1 / 2 / 3","최종 10개 · 시드 1 / 2 / 3"], controls),
    table("100개 신규 방식 중 하나 이상이 당첨 여섯 자리를 담은 회차",["발급 수","시드","원본에 포함","압축에 포함","최종에 포함","최종 적중 방식 수"], unions),
    table("당첨 여섯 자리가 원본에 들어온 회차에서 최종 10개까지 남은 방식",
          ["회차","시드","원본에 포함한 신규 방식 수","압축 50개에 남긴 방식 번호","최종 10개에 남긴 방식 번호"], six_events),
    "<p>각 단계의 회차 수는 100개 방식을 합쳐 같은 회차를 한 번만 센 값이다. 특정 방식 하나를 생성했을 때의 적중 수는 그 방식의 행에서 확인할 수 있다.</p>",
    table("첫 시드에서 신규 방식과 현재 앱을 짝지어 비교한 200개 검정",["발급 수","유효 비교 수","가장 작은 보정 p값","보정 p값 0.05 미만"], comparisons),
    "<h2>원본 250개를 뽑기 전의 공통 조건</h2>",
    f"<p>185개 당첨번호의 여섯 자리를 각 회차 이전 자료로 만든 앱 필수 조건에 대조했다. "
    f"그중 {g['blocked']}회는 모든 실험 방식에서 원본에 들어갈 수 없었다. 나머지 {g['all_pass']}회에도 유형별 추가 조건과 실제 표집 과정이 적용된다. "
    "이 진단은 과거 탈락 지점을 설명한다. 조건을 풀었을 때 같은 매수의 최종 1등 확률이 높아지는지는 이 수치로 판정할 수 없다.</p>",
    table("과거 당첨 여섯 자리의 공통 조건 통과 여부", ["판정", "회차 수"], excluded),
    "<h2>100개 방식별 원본·압축·최종</h2><p>각 열의 시드 순서는 1 / 2 / 3이다. 유형별 단독 재생은 185회차 × 두 유형의 370건이다. 휴대폰 단독 재생은 342~343회의 28개 추첨 전 발급 조건이다. 344회 2개 조건은 미채점이다. 화살표는 원본 250개 → 압축 50개 → 최종 1개에 당첨번호 여섯 자리 전체가 일치한 건수다.</p>",
    table("기준 6개와 신규 100개 전체 비교",["방식","생성 규칙","최종 5개 · 3시드","최종 10개 · 3시드","단독 370건","휴대폰 28건"],primary, "rules"),
    "<details><summary>연속 발급의 원본·압축·최종을 방식별로 펼쳐 보기</summary><p>출현형·미출현 혼합형 두 후보 목록을 단계마다 합쳐 회차당 한 번만 센다. 각 방식이 먼저 뽑은 번호가 다음 유형과 후속 발급 조건에 반영된다.</p>",
    table("여섯 자리 일치 회차 수 · 원본 → 압축 → 최종",["방식","시드1 · 5개","시드1 · 10개","시드2 · 5개","시드2 · 10개","시드3 · 5개","시드3 · 10개"],stages),
    "</details><h2>보조 지표인 끝자리 일치</h2><p>끝 5·4·3자리 이상 일치는 더 긴 일치도 포함하는 누적 집계다. 아래의 후보 선정은 5등 이상 지표의 과거 결과에만 적용된다. 1등 후보 선정에는 여섯 자리 전체 일치가 필요하다.</p>",
    table("끝 세 자리 기준으로 선정한 후보에 대한 여섯 자리 채점",["목표","보조 후보","끝 3자리 이상 · 3시드","여섯 자리 전체 · 3시드"],secondary),
    "<details><summary>100개 방식의 끝 5·4·3자리 이상 적중 횟수 펼쳐 보기</summary>",
    table("시드 1 / 2 / 3의 최종 일치 회차 수", ["방식","끝5 · 5개","끝5 · 10개","끝4 · 5개","끝4 · 10개","끝3 · 5개","끝3 · 10개"],near),
    "</details><h2>휴대폰에 등록된 실제 구매 기록</h2>",
    f"<p>기기에 저장된 구매 행을 당첨 이력과 대조했다. {groups_note}</p>",
    table("구매 기록의 채점 가능 범위와 결과", ["항목","건수 또는 회차 수"], actual),
    f"<p>이전 고정 결과 {counts['verified_reference_rows']:,}건과 기존 방식의 원본·압축·최종을 대조했다. 생성 성과의 단위는 재생 조건별 적중 건수 또는 회차 수다.</p>",
    "</main></body></html>"]
    with (Path(sys.argv[2]) if len(sys.argv) == 3 else folder/"comparison.html").open("x") as handle:
        handle.write("\n".join(content)+"\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
