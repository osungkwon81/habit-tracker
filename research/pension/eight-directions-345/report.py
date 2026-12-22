"""Offline comparison with the same metrics and order for all three layouts."""
import json
from html import escape
from elect import HERE, NAMES, LAYOUTS, digest

data = json.loads((HERE/"results.json").read_text())
assert all(digest(HERE/file)==sha for file,sha in data["hashes"].items())
fresh = data["fresh"]
original = data["original"]
specs = {str(spec["id"]):spec for spec in data["methods"]}
labels = ["① 역방향", "② 자리별 전이", "③ 유사 구간", "④ 적응형", "⑤ 동시 설계", "⑥ 전략 경쟁", "⑦ 직접 생성", "⑧ ①+④+⑤"]


def label(key):
    if key == "0":
        return "현재 방식"
    if int(key) < 0:
        return "균등 무작위"
    return labels[specs[key]["family"]-1]


def table(columns, rows, aria):
    head = "".join(f'<th scope="col">{col}</th>' for col in columns)
    body = []
    for row in rows:
        cells = "".join(f'<td>{cell}</td>' for cell in row[1:])
        body.append(f'<tr><th scope="row">{row[0]}</th>{cells}</tr>')
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{aria}"><table>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def pct(row, metric):
    return f'{row[metric]/row["n"]:.2%}'


def per_thousand(row, metric):
    return f'{1000*row[metric]/row["n"]:,.2f}'


def trend(rows, metric):
    display = pct if metric == "any" else per_thousand
    body = []
    for key in rows:
        item = fresh[key]
        parts = item["periods"]
        status = item["trend"][metric]
        values = [display(row,metric) for row in parts]
        delta = (parts[2][metric]-parts[0][metric])/parts[0]["n"]
        diff = f"{100*delta:+.2f}%p" if metric == "any" else f"{1000*delta:+.2f}"
        text = "연속 증가" if status["rising"] else "—"
        if status["rising"] and status["both_halves"]:
            text = '<strong>연속 증가</strong><small>두 시드 그룹 모두</small>'
        body.append([label(key),*values,diff,text])
    return table(["생성 방식","157~219회","220~282회","283~345회","처음 대비 마지막","세 구간 흐름"],body,"구간별 비교")


def results(keys, panel, section, counts=False):
    rows = []
    for key in keys:
        row = panel[key][section]
        rate = (lambda d,k:f'{d[k]:,}') if counts else pct
        num = rate if counts else per_thousand
        rows.append([label(key),num(row,"seventh"),num(row,"sixth"),f'{row["first"]:,}',rate(row,"multi"),
                     rate(row,"any"),num(row,"total")])
    unit = "총 세트" if counts else "세트 / 천 묶음"
    batch = "총 묶음" if counts else "묶음 비율"
    return table(["생성 방식","정확히 7등<br>"+unit,"6등 이상<br>"+unit,"1등<br>총 세트",
                  "동시 당첨<br>"+batch,"한 세트 이상<br>"+batch,"당첨 합계<br>"+unit],rows,"첫 네 세트 성적")


def uncertainty(keys, metric, against):
    rows = []
    for key in keys:
        if int(key) < 0 or (against and key == "0"):
            continue
        fields = ("vs0", "vs"+str(-1-specs[key]["layout"])) if against else ("0-1","1-2","0-2")
        cells = []
        for field in fields:
            record = data["intervals"][f"{key}/{metric}/{field}"]
            low,high = record["ci95"]
            left,right = record["adjusted"]
            cells.append(f'{record["delta"]:+.2f}<small>95% {low:+.2f} ~ {high:+.2f}</small>'
                         f'<small>보정 {left:+.2f} ~ {right:+.2f}</small>')
        rows.append([label(key),*cells])
    labels = ["현재 대비", "같은 조건 무작위 대비"] if against else ["초기 → 중기","중기 → 후기","초기 → 후기"]
    return table(["생성 방식",*labels],rows,"회차별 차이 구간")


def collapse(name, content):
    return f"<details><summary>{name}</summary>{content}</details>"


def panel(policy):
    chosen = [code for code, spec in specs.items() if spec["layout"] == policy]
    keys = ["0", *chosen, str(-1-policy)]
    count = fresh["0"]["all"]["n"]
    share = ["모든 묶음에 한 쌍", "두 묶음 중 한 묶음에만 한 쌍", "네 끝자리 모두 다름"][policy]
    rising = [label(k) for k in chosen if fresh[k]["trend"]["any"]["rising"]]
    joint = [label(k) for k in chosen if all(fresh[k]["trend"][m]["rising"] for m in ("any","total"))]
    page = [f'<p class="note">후보와 무작위 대조군은 {share} · 현재 방식의 한 쌍 비율 {pct(fresh["0"]["all"],"pairs")}</p>',
            '<h2>네 세트 중 하나라도 당첨된 비율</h2>',
            f'<p>각 구간은 63회, 방식별 {count//3:,}묶음입니다. 연속 증가한 방식이 {len(rising)}개이고 '
            f'당첨 세트 수도 함께 증가한 방식은 {len(joint)}개입니다.</p>',
            trend(keys,"any"),'<h2>당첨 세트 수의 변화</h2>',
            '<p>1,000묶음당 당첨 세트 수입니다. 두 세트가 함께 당첨되면 두 건으로 셉니다.</p>',trend(keys,"total"),
            '<h2>첫 네 세트의 등수별 성적</h2>',
            '<p>7등은 끝 한 자리만 일치한 세트입니다. 6등 이상에는 1등이 포함됩니다. 1등은 전체 누적 횟수입니다.</p>',
            results(keys,fresh,"all"),
            collapse("누적 당첨 횟수",results(keys,fresh,"all",True)),
            collapse("345회 결과만 보기",'<p>4조 408182 · 방식별 '+f'{data["seeds"]:,}묶음</p>'+results(keys,fresh,"last",True)),
            collapse("기존 시드 3개로 재현한 성적",'<p>방식별 567묶음입니다. 절반 한 쌍 정책에서는 세 시드 중 두 개에 한 쌍을 적용했습니다.</p>'+results(keys,original,"all",True))]
    events = []
    for key in keys:
        for event in fresh[key]["firstEvents"]:
            events.append([label(key),f'{event["round"]}회',f'{event["group"]}조 {event["number"]}',
                           f'{event["slot"]}번째',f'{event["offset"]}'])
    page.append(collapse("1등 번호 적중 내역",table(["방식","회차","일반 당첨번호","세트 순서","시드 오프셋"],events,"1등 적중 내역")))
    page.append('<h2>회차별 차이와 불확실성</h2><p>모든 값은 1,000묶음당 차이입니다. 같은 회차의 시드를 한데 묶어 계산했습니다. '
                '구간에 0이 들어가면 증가와 감소를 구별하기 어렵습니다.</p>')
    page.append(collapse("한 세트 이상 당첨된 묶음 수의 구간별 변화",uncertainty(keys,"any",False)))
    page.append(collapse("총 당첨 세트 수의 구간별 변화",uncertainty(keys,"total",False)))
    for key, title in [("any","한 세트 이상"),("total","총 당첨 세트"),("sixth","6등 이상"),("multi","두 세트 동시 당첨")]:
        page.append(collapse(f"{title} · 현재 방식과 무작위 대비 차이",uncertainty(keys,key,True)))
    page.append(collapse("선정된 실험 설정",table(["방법","식별 번호","기간 설정","모드","반영 강도","선택 옵션","배치 유형"],[
        [label(k),k,specs[k]["window"],specs[k]["mode"],specs[k]["trust"],specs[k]["option"],specs[k]["shape"]] for k in chosen
    ],"선정된 설정")))
    return "".join(page)


def render():
    search = data["design"]
    rows = fresh["0"]["all"]
    page = ['''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>연금복권 · 첫 네 세트의 당첨 추세</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f8f6;color:#152e2b;font:16px/1.65 system-ui,sans-serif;word-break:keep-all}
main{max-width:1170px;margin:auto;padding:36px 24px 80px}h1{font-size:clamp(25px,4vw,38px);letter-spacing:-1px;line-height:1.3;margin:0 0 12px}
h2{font-size:22px;letter-spacing:-.6px;margin:36px 0 5px}p{max-width:92ch;margin:6px 0 17px;color:#3d5450}
small,.note{font-size:13px;color:#506762}small{display:block;font-weight:400}strong{color:#076856}nav{display:flex;flex-wrap:wrap;gap:7px;margin-top:20px}
button{appearance:none;cursor:pointer;padding:9px 16px;min-height:44px;border:1px solid #acc9c0;border-radius:8px;background:white;
font:inherit;font-size:15px;font-weight:650;color:#134a40}button[aria-pressed=true]{background:#08655a;border-color:#08655a;color:white}
.scroll{border:1px solid #d7e2de;border-radius:9px;overflow:auto;background:white;margin:13px 0}
table{border-spacing:0;min-width:100%;font-variant-numeric:tabular-nums;font-size:14px;white-space:nowrap}
th,td{text-align:right;padding:11px 14px;border-bottom:1px solid #e5ece9}
th:first-child{position:sticky;left:0;text-align:left;background:white;box-shadow:1px 0 #e5ece9}
thead th,thead th:first-child{background:#e7f0eb;font-size:13px;line-height:1.4;color:#28483f}
tbody tr:last-child>*{border-bottom:0}tbody tr[data-current]>*{background:#e9f7f1;color:#07594d}
details{margin:9px 0;border-bottom:1px solid #d3e1db}summary{font-weight:650;padding:10px 0;cursor:pointer;color:#075f53}
li{margin:8px 0}button:focus-visible,summary:focus-visible,.scroll:focus-visible{outline:3px solid #006c92}
@media(max-width:700px){main{padding:20px 14px 60px}th,td{padding:9px}th:first-child{min-width:96px;max-width:120px;white-space:normal}
button{padding:8px 10px;font-size:14px}p{font-size:15px}}
@media print{nav{display:none}.scroll{overflow:visible}table{white-space:normal;font-size:10px}th,td{padding:4px}}
</style></head><body><main><h1>연금복권 첫 네 세트의 당첨 추세</h1>''']
    page.append(f'<p>157~345회 · 추첨 189회 · 새 시드 {data["seeds"]:,}개 · 방식별 {rows["n"]:,}묶음</p>'
                '<p>한 세트는 1~5조에 공통으로 쓰는 여섯 자리입니다. 일반 당첨번호만 비교했습니다. '
                '시드는 같은 추첨을 다른 난수로 재현한 횟수입니다.</p><nav aria-label="끝자리 중복 정책">')
    for i,layout in enumerate(LAYOUTS):
        page.append(f'<button type="button" aria-controls="policy{i}" aria-pressed="{str(i==0).lower()}">{escape(layout)}</button>')
    page.append('</nav>')
    for i in range(3):
        hidden = " hidden" if i else ""
        page.append(f'<section id="policy{i}"{hidden}>{panel(i)}</section>')
    page.append('<h2>비교한 방법</h2><ol>')
    descriptions = [
        "끝자리부터 앞쪽으로 한 자리씩 생성하고, 이미 뽑은 뒷자리와 함께 나왔던 숫자를 반영합니다.",
        "자리마다 직전 숫자 또는 이전 회차와의 차이를 보고 다음 숫자를 뽑습니다.",
        "최근 2~5회와 닮은 과거 구간을 찾아 그 다음에 나온 숫자의 분포를 사용합니다.",
        "네 생성 방식 중 하나를 선택하고 해당 추천이 당첨되거나 빗나간 결과로 다음 선택 가중치를 조정합니다.",
        "여러 묶음을 통째로 만들고 자리별 분산과 앞·뒤 두 자리 빈도를 함께 평가합니다.",
        "네 방식의 가상 추천 성적을 매회 갱신하고 직전까지 가장 좋았던 방식으로 발급합니다.",
        "6자리 난수와 간격·대칭·구역 배치를 이용해 네 번호를 직접 만듭니다.",
        "역방향 모형 네 개의 선택 비중을 시점별로 조정하고 네 세트를 묶어서 평가합니다."
    ]
    page.extend(f'<li><b>{name}</b> · {description}</li>' for name,description in zip(NAMES,descriptions))
    page.append('</ol><h2>평가 기준</h2>')
    page.append(f'<p>원본·압축 후보군 없이 8가지 방식과 끝자리 조건 3가지를 조합했습니다. '
                f'{search["tried"]:,}개 설정 중 같은 방식과 조건에서 발급 번호와 순서가 같은 {search["tried"]-search["unique"]:,}개를 제외했습니다. '
                '1~64회는 초기 이력, 65회부터 적응형 학습, 97~126회 탐색, 127~156회 방식별 후보 확정 순입니다.</p>')
    page.append('<p>세 구간의 비율이 두 번 모두 올라야 연속 증가로 표시합니다. 새 시드를 두 그룹으로 나눠 같은 순서가 유지되는지도 확인했습니다. '
                '비교 구간은 9회 단위로 연속 추출한 회차 묶음으로 10만 번 재계산했습니다. '
                f'보정 구간에는 사전에 정의한 {data["intervalMethod"]["family"]}개 차이에 본페로니 보정을 적용했습니다. '
                '과거에 여러 번 사용한 추첨 자료이므로 미래 추첨에 대한 예측력은 별도 확인이 필요합니다.</p>')
    page.append('''</main><script>
const buttons = document.querySelectorAll("nav button");
for (const b of buttons) b.addEventListener("click", () => {
  for (const other of buttons) {
    other.setAttribute("aria-pressed", String(b === other));
    document.getElementById(other.getAttribute("aria-controls")).hidden = other !== b;
  }
});
for (const row of document.querySelectorAll("tbody tr")) {
  if (row.cells[0].textContent === "현재 방식") row.setAttribute("data-current", "");
}
</script></body></html>''')
    with (HERE/"comparison.html").open("x") as out:
        out.write("".join(page))


if __name__ == "__main__":
    render()
