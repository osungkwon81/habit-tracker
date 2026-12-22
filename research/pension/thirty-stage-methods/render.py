"""Render the frozen 30-case comparison in Korean without external assets."""
import json
from html import escape
from pathlib import Path
import sys


CONTROLS = {
    0: "현재 앱",
    -1: "직전 끝 세 자리 250종",
    -12: "이전 12번 · 최종 적격 후보 균등 선택",
    -14: "이전 14번 · 합계 빈도를 가능한 조합 수로 보정",
    -17: "이전 17번 · 발급 번호와 덜 겹친 자리쌍 우선",
}
FAMILIES = [(7, "원본"), (15, "압축"), (25, "최종"), (30, "결합")]
SEEDS = ["sequence", "replicate", "third"]


def label(arm):
    if arm == 0:
        return "현재 앱"
    if arm == -1:
        return "250종"
    return f"이전 {abs(arm)}" if arm < 0 else str(arm)


def funnel(record, key="hits"):
    counts = record[key]
    return " → ".join(str(counts[stage]) for stage in ["raw", "short", "final"])


def hits(record, key):
    return record[key]["hits"]["final"]


def table(title, headings, rows):
    columns = "".join(f"<th scope='col'>{escape(s)}</th>" for s in headings)
    body = []
    for row in rows:
        cells = "".join(f"<td>{escape(str(value))}</td>" for value in row[1:])
        body.append(f"<tr><th scope='row'>{escape(str(row[0]))}</th>{cells}</tr>")
    return (
        "<div class='scroll' tabindex='0' role='region' "
        f"aria-label='{escape(title)}'><table><caption>{escape(title)}</caption>"
        f"<thead><tr>{columns}</tr></thead><tbody>{''.join(body)}</tbody></table></div>"
    )


def render(folder, target):
    plan = json.loads((folder / "plan.json").read_text())
    data = json.loads((folder / "results.json").read_text())
    names = {int(i): v for i, v in plan["cases"].items()}
    cases = list(range(1, 31))
    if set(names) != set(cases):
        raise ValueError("결과표에 실험 방식 1~30번이 모두 필요합니다.")
    names.update(CONTROLS)
    order = [*CONTROLS, *cases]
    metrics = {i: data["methods"][str(i)] for i in order}
    selected = {k: int(data["nominees"][str(k)]) for k in (5, 10)}

    primary = []
    stages = []
    for i in order:
        m = metrics[i]
        family = "기준" if i in CONTROLS else next(f for end, f in FAMILIES if i <= end)
        primary.append([label(i), family, names[i], *[hits(m, seed + str(k)) for seed in SEEDS for k in (5, 10)]])
        stages.append([label(i), funnel(m["sequence5"]), funnel(m["sequence10"]), funnel(m["historical"]),
                       funnel(m["phone"]), funnel(m["sequence5"], "fate_of_new_raw"),
                       funnel(m["sequence10"], "fate_of_new_raw")])

    nominees = []
    compare = []
    for count in (5, 10):
        for i in dict.fromkeys([0, -12, -14, -17, selected[count]]):
            m = metrics[i]
            nominees.append([f"{count}개", label(i), *[hits(m, f"{period}_{seed}{count}")
                            for seed in SEEDS for period in ("early", "late")]])
    for i in cases:
        stats = [data["primary_paired"][str(n)][str(i)] for n in (5, 10)]
        values = []
        for stat in stats:
            lo, hi = stat["ci95_bonferroni60_pp"]
            values += [f"{stat['difference_pp']:+.2f}", f"{lo:+.2f} ~ {hi:+.2f}", f"{stat['p_bonferroni60']:.4f}"]
        compare.append([label(i), *values])

    content = ["""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>연금복권 30개 방식 비교</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1320px;padding:clamp(16px,3vw,40px);font-family:system-ui,sans-serif;color:#1a302b;line-height:1.6}
h1,h2{line-height:1.35}h2{margin:2.3rem 0 .6rem}p{max-width:84ch}.scroll{overflow:auto;margin-bottom:1.5rem}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}caption{text-align:left;font-weight:650;padding:.3rem 0}
th,td{padding:.35rem .65rem;border-bottom:1px solid #d7dfdd;text-align:left;white-space:nowrap}thead{background:#ecf3f0}tbody th{font-weight:600}
.cases td:nth-child(3){white-space:normal;min-width:15em;max-width:32em}.scroll:focus{outline:2px solid #25705d}
@media print{body{max-width:none;padding:0;font-size:9pt}.scroll{overflow:visible}th,td{padding:.12rem .25rem;white-space:normal}.cases td:nth-child(3){min-width:0}thead{display:table-header-group}tr{break-inside:avoid}}
</style></head><body><main><h1>연금복권 30개 생성 방식 비교</h1>
<p>일반 당첨번호 끝 세 자리 이상이 맞으면 적중으로 셌다. 157~341회 185회차에서 같은 수의 번호를 뽑고, 회차당 최종 5개와 10개 중 하나 이상이 적중했는지를 각각 집계했다. 세 시드는 같은 추첨 이력을 다른 생성 난수로 재생한 결과다.</p>"""]
    for k in (5, 10):
        i = selected[k]
        stat = lambda arm: " / ".join(str(hits(metrics[arm], seed + str(k))) for seed in SEEDS)
        content.append(f"<p><strong>최종 {k}개 후보는 {i}번</strong>이다. 시드 1·2·3 순서로 "
                       f"후보는 {stat(i)}회, 현재 앱은 {stat(0)}회 적중했다.</p>")
    robust = []
    for k in (5, 10):
        for control in (0, -12, -14, -17):
            ahead = [str(i) for i in cases if all(hits(metrics[i], f"{s}{k}") > hits(metrics[control], f"{s}{k}") for s in SEEDS)]
            robust.append([f"최종 {k}개", label(control), ", ".join(ahead) or "없음"])
    content += [table("같은 185회차에서 세 시드 모두 비교 대상보다 많이 적중한 신규 방식",
                      ["발급 개수", "비교 대상", "신규 방식 번호"], robust),
                "<p>이 표는 세 번의 재생 결과를 기술한다. 앞 구간으로 후보를 선정한 절차와 60개 비교 보정 결과는 아래 표에 담았다.</p>"]
    checks = data["verification"]
    d = checks["diversity"]["sequence"]["5"]
    content.append(f"<p>첫 시드에서 신규 30개 방식이 고른 최종 5개 묶음은 회차당 평균 "
                   f"{d['distinct_set_count']['mean']:.2f}종이었다. 기존 고정 결과와 대조한 {checks['verified_reference_rows']:,}건은 "
                   f"원본·압축·최종 번호와 일치했다. 전체 기록 중 미완료는 {checks['diagnostics']['failed_rows']:,}건이다.</p>")
    content += ["<h2>시드별 최종 적중 회차</h2><div class='cases'>",
                table("단위는 적중 회차 수", ["방식", "변경 단계", "생성 규칙", "시드1 · 5개", "시드1 · 10개",
                      "시드2 · 5개", "시드2 · 10개", "시드3 · 5개", "시드3 · 10개"], primary), "</div>",
                "<h2>원본에서 최종까지의 생존</h2><p>화살표는 원본 → 압축 → 최종 순서다. 연속 생성에서는 각 방식이 자기 앞 번호를 다음 생성에 반영한다. 두 유형의 원본 250개와 압축 50개는 단계별로 합쳐 회차당 한 번만 센다. 신규 원본 적중은 현재 앱 원본에 없고 실험 방식 원본에만 있었던 당첨 끝 세 자리를 추적한다.</p>",
                "<p>단독 생성은 185회차에서 출현형·미출현 혼합형 각 1건씩 총 370건이다. 휴대폰 기록은 342회 5건, 343회 23건의 추첨 전 발급 조건을 재생했다. 344회 2건은 추첨 대기로 채점에서 제외했다. 8~15번은 바뀐 50개에서 첫 선호 번호를 고를 때 원본 시드로 선택 함수를 다시 시작한다. 이 방식들의 최종 차이에는 압축과 후속 난수 순서가 함께 작용한다.</p>",
                table("시드 1의 연속 생성 및 단독 발급", ["방식", "연속 5개", "연속 10개", "단독 370건",
                      "휴대폰 28건", "신규 원본 적중 → 최종 5개", "신규 원본 적중 → 최종 10개"], stages),
                "<h2>선정 후보의 앞·뒤 구간</h2><p>앞은 157~279회 123회차, 뒤는 280~341회 62회차다. 앞 구간의 시드 1·2가 후보 선정에 쓰였다. 시드 3은 선정에 쓰지 않았다. 뒤 구간도 이전 실험에서 이미 사용한 과거 추첨 자료다.</p>",
                table("후보 및 기존 방식의 적중 회차", ["최종 개수", "방식", "시드1 앞", "시드1 뒤", "시드2 앞",
                      "시드2 뒤", "시드3 앞", "시드3 뒤"], nominees),
                "<h2>현재 앱과의 회차별 차이</h2><p>전체 185회차의 첫 시드에 대해 30개 방식 × 두 발급 개수를 비교했다. 차이는 적중 회차 비율의 퍼센트포인트 차이다. 보정 구간과 p값은 총 60개 비교를 반영한다.</p>",
                table("현재 앱 대비 적중률 차이와 불확실성", ["방식", "5개 차이(%p)", "5개 보정 95% 구간(%p)",
                      "5개 보정 p", "10개 차이(%p)", "10개 보정 95% 구간(%p)", "10개 보정 p"], compare),
                "</main></body></html>"]
    trace_path = folder / "trace-eight.json"
    if trace_path.exists():
        trace = json.loads(trace_path.read_text())
        if trace["frozen_sha256"] != data["frozen_sha256"] or trace["matched_all_fields"] != 955:
            raise ValueError("8번 출처 진단과 고정 후보의 대응 오류")
        trace_rows = []
        for k in (5, 10):
            for j, seed in enumerate(SEEDS, start=1):
                v = trace["groups"][seed + str(k)]
                trace_rows.append([f"최종 {k}개", j, v["retained"], v["outside"], v["both"]])
        content[-1:-1] = ["<h2>8번 최종 적중 번호의 출처</h2><p>선정 후 8번의 고정 결과 955건을 같은 번호로 재현해 출처를 확인했다. 기존 압축 50개에 들었던 상위 25개와 그 50개 밖에서 새로 포함한 25개 중 어느 쪽 번호가 실제로 적중했는지 회차별로 집계했다.</p>",
                           table("회차별 적중 번호 출처", ["발급 개수", "시드", "기존 상위에서만", "새로 포함한 후보에서만", "양쪽 모두"], trace_rows)]
    with target.open("x") as out:
        out.write("\n".join(content) + "\n")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    render(folder, Path(sys.argv[2]) if len(sys.argv) == 3 else folder / "comparison.html")
