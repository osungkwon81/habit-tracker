"""Build the offline, mobile-readable comparison from the sealed summary."""
from html import escape
import json

from rank_cases import HERE, sha


def read(name):
    return json.loads((HERE / name).read_text())


result = read("results.json")
lock = read("locked.json")
search = read("screen.json")
assert all(sha(path) == expected for path, expected in result["hashes"].items())
assert all(sha(path) == expected for path, expected in lock["hashes"].items())
methods = result["methods"]
labels = {row["id"]:row["name"] for row in methods if row["id"] < 0}
for name, key in result["goals"].items():
    labels[key] = labels.get(key, "") + (" · " if key in labels else "") + name
codes = [-1, -2, *(key for key in labels if key > 0), -3, -4]
names = {key:labels[key] if key < 0 else f"{labels[key]} · {key:,}번" for key in codes}


def n(x):
    return f"{x:,}"


def percent(x, denominator):
    return f"{x/denominator:.2%}"


def frame(columns, rows, label):
    head = "".join(f'<th scope="col">{col}</th>' for col in columns)
    lines = []
    for row in rows:
        cells = "".join(f"<td>{cell}</td>" for cell in row[1:])
        lines.append(f'<tr><th scope="row">{row[0]}</th>{cells}</tr>')
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{label}"><table>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(lines)}</tbody></table></div>')


def final_table(panel, key, normalised):
    rows = []
    for code in codes:
        stats = panel[str(code)][key]
        count = stats["n"]
        def metric(name):
            return f"{1000*stats[name]/count:,.2f}" if normalised else n(stats[name])
        def rate(name):
            return percent(stats[name], count) if normalised else n(stats[name])
        rows.append([names[code], metric("seventh"), metric("sixth"), n(stats["first"]), rate("multi"),
                     rate("any"), rate("pairs"), n(stats["failed"])])
    prefix = "세트/천 묶음" if normalised else "세트"
    unit = "비율" if normalised else "묶음"
    return frame(["생성 방식", "정확히 7등<br>" + prefix, "6등 이상<br>" + prefix, "1등<br>총 세트",
                  "2세트 동시<br>" + unit, "1세트 이상<br>" + unit, "끝자리 한 쌍<br>" + unit,
                  "미완성<br>묶음"], rows, "최종 네 세트 결과")


def stages(panel, key):
    rows = []
    for code in codes:
        record = panel[str(code)][key]
        copies = record["n"]
        rows.append([names[code], f'{record["rawCoverage"]/copies:.1f} → {record["shortCoverage"]/copies:.1f} → 4',
                     *[f'{record[a]/copies:.3f} → {record[b]/copies:.3f} → {record[c]/copies:.3f}'
                       for a,b,c in [("raw7","short7","seventh"), ("raw6","short6","sixth")]],
                     f'{n(record["rawExactBatches"])} → {n(record["shortExactBatches"])} → {n(record["first"])}'])
    return frame(["생성 방식", "서로 다른 끝 두 자리<br>평균 종류 수", "7등<br>평균 세트", "6등 이상<br>평균 세트",
                  "1등 번호 포함<br>총 묶음"], rows, "단계별 당첨 번호 잔존")


def uncertainty(key):
    values = result["differences"].get(f"{key}/-1")
    if not values:
        return [names[key], "미완성 포함", "—", "—", "—"]
    cells = [names[key]]
    for field in ("seventh", "sixth", "multi", "any"):
        item = values[field]
        low, high = item["ci95"]
        adj_low, adj_high = item["family95"]
        cells.append(f'{item["difference"]:+.2f}<small>{low:+.2f} ~ {high:+.2f}</small>'
                     f'<small>보정 {adj_low:+.2f} ~ {adj_high:+.2f}</small>')
    return cells


def first_events(panel):
    rows = []
    for code in codes:
        for event in panel[str(code)]["firstEvents"]:
            source = {"A":"출현형","B":"미출현 혼합형","U":"통합"}[event["pool"]]
            rows.append([names[code], f'{event["draw"]}회', f'{event["group"]}조 {event["number"]}',
                         source, f'{event["raw"]} → {event["shortlist"]} → {event["issued"]}', event["offset"]])
    return frame(["방식", "회차", "1등 번호", "후보 묶음", "원본 → 압축 → 최종 순번", "시드 오프셋"], rows,
                 "1등 번호 추적") if rows else "<p>첫 네 세트에 남은 1등 번호가 없습니다.</p>"


def by_period(panel):
    header = ["생성 방식", "157~219회", "220~282회", "283~345회"]
    rows = []
    for code in codes:
        cells = [names[code]]
        for row in panel[str(code)]["segments"]:
            cells.append(f'6등 이상 {percent(row["sixth"], row["n"])}<small>동시 당첨 {percent(row["multi"], row["n"])}</small>')
        rows.append(cells)
    return frame(header, rows, "63회 구간별 비교")


def render_panel(panel_name, part):
    panel = result["panels"][panel_name]
    row = panel["-1"][part]
    count = row["n"]
    subtitle = "345회 한 회차" if part == "last" else "157~345회 189개 회차"
    if part == "last":
        subtitle += " · 일반 당첨번호 4조 408182"
    content = [f'<p class="summary">{subtitle} · 방식별 {n(count)}묶음 · 총 {n(count * 4)}세트 기준</p>',
               '<h2>실제 구매 단위인 첫 4세트</h2>',
               '<p>7등은 끝 한 자리만 일치한 세트입니다. 6등 이상은 끝 두 자리 이상 일치한 세트로 1등을 포함합니다. '
               '동시 당첨은 4세트 중 두 세트가 함께 7등 이상에 당첨된 묶음입니다.</p>',
               final_table(panel, part, True),
               '<details><summary>누적 횟수 보기</summary>', final_table(panel, part, False), '</details>',
               '<h2>원본 500개 → 압축 100개 → 최종 4세트</h2>',
               '<p>현재 방식은 출현형과 미출현 혼합형의 후보 수를 합산했습니다. 1등 번호는 해당 단계에 한 번이라도 포함된 묶음 수입니다.</p>',
               stages(panel, part)]
    if part == "all":
        content.extend(['<details><summary>첫 4세트에 남은 1등 번호와 단계별 순번</summary>', first_events(panel), '</details>'])
    if panel_name == "fresh" and part == "all":
        content.extend(['<details><summary>63회 구간별 6등 이상 및 동시 당첨 비율</summary>', by_period(panel),
                        '<p class="note">끝 두 자리를 모두 다르게 뽑으므로 한 묶음에 6등 이상은 최대 한 세트입니다.</p></details>',
                        '<h2>현재 방식과의 차이</h2>',
                        '<p>1,000묶음당 증감과 회차 단위 95% 구간입니다. 마지막 줄은 최종 비교 수를 보정한 구간입니다.</p>',
                        frame(["비교 방식", "7등 세트", "6등 이상 세트", "동시 당첨 묶음", "1세트 이상 묶음"],
                              [uncertainty(k) for k in codes if k != -1], "현재 방식 대비 증감"),
                        '<p class="note">같은 회차의 시드는 한데 묶고 인접한 13회씩 순환 추출해 189회를 만드는 과정을 3만 번 반복했습니다. '
                        '보정 범위는 현재 방식 및 무작위와의 최종 비교 쌍에 네 지표를 곱한 수입니다. 과거 회차를 반복해 고른 효과는 남아 있습니다.</p>'])
    return "".join(content)


def render():
    page = ['''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>연금복권 4세트 · 통합 생성 비교</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f9f8;color:#182f2b;font:16px/1.65 system-ui,sans-serif;word-break:keep-all}
main{max-width:1220px;margin:auto;padding:34px 24px 72px}h1{font-size:clamp(26px,4vw,38px);letter-spacing:-1px;line-height:1.28;margin:.4em 0}
h2{font-size:22px;letter-spacing:-.6px;margin:36px 0 5px}p{max-width:91ch;margin:6px 0 17px;color:#435a55}
.summary{font-weight:650;color:#075b50;font-variant-numeric:tabular-nums;margin-top:14px}.note,small{font-size:13px;color:#51635e}
small{display:block;font-weight:400}header{padding-bottom:10px}nav{display:flex;flex-wrap:wrap;gap:7px}
button{appearance:none;border:1px solid #b8cbc6;border-radius:8px;background:white;color:#12443d;font:inherit;
font-size:15px;font-weight:650;min-height:44px;padding:8px 15px;cursor:pointer}button[aria-pressed=true]{background:#08655a;color:white;border-color:#08655a}
.scroll{border:1px solid #dbe6e2;border-radius:10px;overflow:auto;background:white;margin:14px 0}
table{border-spacing:0;min-width:100%;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
th,td{padding:12px 14px;text-align:right;border-bottom:1px solid #e5ece9}th:first-child{text-align:left;position:sticky;left:0;background:white;box-shadow:1px 0 #e5ece9}
thead th,thead th:first-child{background:#e7efec;color:#25433e;font-size:13px;line-height:1.45}tr:last-child td,tbody tr:last-child th{border-bottom:0}
tbody tr:first-child>*{background:#eaf7f2;color:#07584c}summary{font-weight:650;color:#075e53;cursor:pointer;padding:10px 0}
details{margin:10px 0;border-bottom:1px solid #d4e3dd}li{margin:8px 0}button:focus-visible,summary:focus-visible,.scroll:focus-visible{outline:3px solid #006e85}
@media(max-width:700px){main{padding:19px 14px 60px}th,td{padding:10px 9px}th:first-child{max-width:134px;white-space:normal;min-width:102px}p{font-size:15px}button{font-size:14px}}
@media print{nav{display:none}.scroll{overflow:visible}table{white-space:normal;font-size:10px}th,td{padding:5px}}
</style></head><body><main><header><h1>연금복권 첫 4세트 비교</h1>''']
    page.append(f'<p>유형별 250개씩 뽑는 현재 방식과 통합 500개 방식을 비교했습니다. '
                f'서로 다른 발급 결과 {n(result["unique"])}개를 탐색한 뒤 별도로 정한 새 시드 {n(result["seeds"])}개로 다시 생성했습니다.</p></header>')
    panels = [("fresh", "all", "새 시드 전체"), ("fresh","last","345회만"), ("original","all","기존 시드 3개"), ("prior-six","all","직전 검증 시드 6개")]
    page.append('<nav aria-label="결과 구간">')
    for index, (_, _, label) in enumerate(panels):
        page.append(f'<button type="button" aria-pressed="{str(index==0).lower()}" aria-controls="panel{index}">{label}</button>')
    page.append('</nav>')
    for index, (panel_name, part, _) in enumerate(panels):
        hidden = " hidden" if index else ""
        page.append(f'<section id="panel{index}"{hidden}>{render_panel(panel_name, part)}</section>')
    page.append('<h2>방식별 선택 규칙</h2><ul>')
    page.append('<li><strong>현재</strong> · 55837번의 두 후보 묶음을 번갈아 쓰고 끝자리를 최대 한 쌍까지 허용합니다.</li>')
    page.append('<li><strong>통합·기존 발급</strong> · 같은 중복 형태 배분과 앞 두 자리 분산을 500개와 100개에 적용하고 현재의 첫 4세트 선택 규칙을 씁니다.</li>')
    for row in methods:
        if row["id"] <= 0:
            continue
        page.append(f'<li><strong>{escape(names[row["id"]])}</strong> · 원본은 {row["raw"]}, 압축은 {row["compression"]}. '
                    f'끝 한 자리는 {row["ending"]}, 끝 두 자리는 {row["tail"]}. '
                    f'{row["pairing"]} · {row["preference"]} · {row["schedule"]}.</li>')
    page.append('<li><strong>끝 두 자리 균등·한 쌍</strong> · 00~99마다 5개를 만들고 하나씩 남겨 세 번째 세트에서 한 쌍을 시도합니다.</li>'
                '<li><strong>균등 무작위</strong> · 같은 후보 수와 최종 중복 한도 아래에서 가능한 번호를 균등하게 고릅니다.</li></ul>')
    page.append(f'<h2>비교 범위와 해석</h2><p>후보 번호는 전체 조합에 부여한 식별 번호입니다. '
                f'1~156회를 초기 이력으로 쓰고 매회 추첨 직전까지의 당첨번호만 입력했습니다. '
                f'157~282회에서 {n(search["tried"])}개 설정을 평가했습니다. 발급 미완성 {n(search["totals"].get("failed_cases",0))}개와 '
                f'발급 결과 중복 {n(search["duplicates"])}개를 제외했습니다. 283~345회에서 다른 시드 32개로 목표별 후보를 정했습니다.</p>')
    page.append('<p>각 세트는 1~5조 공통 여섯 자리입니다. 일반 당첨번호만 집계하고 보너스는 제외했습니다. 당시의 개인별 제외 번호는 추정하지 않았습니다. '
                '여러 시드를 써도 추첨은 189회입니다. 과거 결과에 맞춘 순위는 이후 회차에서 달라질 수 있습니다.</p>')
    page.append('''</main><script>
const buttons=document.querySelectorAll("nav button");
for(const button of buttons)button.addEventListener("click",()=>{
  for(const item of buttons){
    const selected=item===button;
    item.setAttribute("aria-pressed",String(selected));
    document.getElementById(item.getAttribute("aria-controls")).hidden=!selected;
  }
});
</script></body></html>''')
    with (HERE / "comparison.html").open("x") as output:
        output.write("".join(page))


if __name__ == "__main__":
    render()
