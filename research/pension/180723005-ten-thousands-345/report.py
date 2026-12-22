import csv, hashlib, json, datetime, math, html
from pathlib import Path
from extract import read

def ratio(x,n):
    return f'{x:,} / {n:,} ({100*x/n:.2f}%)'
def interval(x,n):
    z=1.95996398454
    p=x/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    radius=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/(1+z*z/n)
    return f'{100*(center-radius):.1f}~{100*(center+radius):.1f}%'
def table(header,rows):
    return ('<div class="wrap" tabindex="0"><table><thead><tr>'+
            ''.join('<th scope="col">'+html.escape(str(v))+'</th>' for v in header)+
            '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+
            '</tbody></table></div>')
def read_trials(prefix):
    rows=read(prefix+'null.csv')
    assert rows and all(int(r['trial'])==n for n,r in enumerate(rows))
    return rows
def trial_summary():
    grid,votes,ca,ex,cr,wide,final,rob=[read_trials(p) for p in ('','votes-','cascade-','expanded-','cross-','widths-','four-stage-','robust-')]
    def found(i):
        return max(int(grid[i]['blendBoth']),int(grid[i]['stageBoth']),*[int(l[i]['both']) for l in (votes,ca,ex,cr)])
    common=min(map(len,[grid,votes,ca,ex,cr]))
    all_n=min(common,len(wide),len(final))
    rates=[
        ('혼합·2단계에서 7회 이상',sum(max(int(t['stageBoth']),int(t['blendBoth']))>=7 for t in grid),len(grid)),
        ('3단계까지 기본 탐색에서 9회 이상',sum(found(i)>=9 for i in range(common)),common),
        ('압축 개수 25종 추가 탐색만으로 10회',sum(int(t['both'])==10 for t in wide),len(wide)),
        ('4단계 압축만으로 10회',sum(int(t['perfect']) for t in final),len(final)),
        ('3단계에서 설정을 바꿔도 8회 이상',sum(int(t['example'])!=0 for t in rob),len(rob)),
        ('공통 이력에서 한 방식이라도 10회',sum(found(i)==10 or int(wide[i]['both'])==10 or int(final[i]['perfect']) for i in range(all_n)),all_n)]
    print("Simulation rates",rates)
    rows=[[label,ratio(x,n),interval(x,n)] for label,x,n in rates]
    return (f'<p>만의 자리만 0~9 사이에서 매회 독립적으로 뽑아 이력을 바꾸고 같은 방식으로 탐색했습니다. 4단계 압축만으로도 <strong>{ratio(rates[3][1],rates[3][2])}</strong>에서 10회를 전부 맞힌 후보가 나왔습니다. 미래를 예측하는 정보가 없어도 많은 방식 중 최고 기록을 고르면 이런 결과가 나옵니다.</p>'+
            table(["이력에서 조건을 달성한 후보가 있나","해당 이력 / 모의 이력","모의 비율의 95% 구간"],rows)+
            '<p class="note">표본 단위는 가상 이력 한 벌입니다. 각 행은 같은 순서의 이력 중 해당 실험이 마친 부분을 사용했으며 서로 더하지 않습니다. 마지막 행은 각 방식이 공통으로 마친 이력만 비교했습니다. 구간은 모의 이력 비율에 대한 윌슨 구간입니다. 실제 당첨 확률을 추정한 구간은 아닙니다.</p>'
            '<p class="note">기본 탐색은 가중합·2단계·순위 투표와 3가지 압축 개수의 3단계 방식입니다. 8회 유지 조건은 10 → 7 → 4 → 1 교차 방식에서 186,368가지 기간·동점 변형을 모두 통과하고, 첫 2세트도 4회를 유지하는 것입니다. 동일한 끝 네 자리를 전제로 하므로 앞 네 자리 선정 자체의 영향은 빠져 있습니다.</p>')
def validation():
    temporal=read('temporal.csv')
    locked=read('temporal-locked.csv')
    assert {t['id'] for t in locked if t['id']!='0'}=={t['id'] for t in temporal}
    base=read('later.csv')
    first=min(base,key=lambda t:(-bin(int(t['bits'])&31).count("1"),int(t['id'])))
    early=bin(int(first['bits'])&31).count("1")
    late=bin(int(first['bits'])>>5).count("1")
    pair=bin(int(first['bits'])&128).count("1")
    rows=[['점수 조합',first['id'],f'{early}/5회',f'{pair}/1회',f'{late}/5회']]
    compare=[]
    compare.append(['점수 조합',len(base),f"{sum(bin(int(t['bits'])>>5).count('1') for t in base)/len(base):.2f}회"])
    for key,name in [('3','3단계'),('4','4단계')]:
        data=[x for x in temporal if x['stage']==key]
        first=min(data,key=lambda x:int(x['id']))
        assert all(int(t['training'])==5 and t['opps2']=='1' and t['opps4']=='5' for t in data)
        rows.append([name,first['id'],'5/5회',f"{first['first2']}/1회",f"{first['first4']}/5회"])
        compare.append([name,len(data),f"{sum(int(t['first4']) for t in data)/len(data):.2f}회"])
    print("Temporal",rows,compare)
    return ('<p>282회까지 끝 네 자리가 맞은 5번으로 규칙을 정하고, 이후 283~345회에 적용했습니다. 후반의 기회는 첫 2세트 1번, 첫 4세트 5번입니다. 각 칸은 <strong>3등 이상 적중 / 4등 이상 기회</strong>입니다.</p>'+
            table(["방식","대표 번호","앞 구간 4세트","후반 2세트","후반 4세트"],rows)+
            '<p>앞 구간에서 적중 수가 같은 후보는 작은 번호를 우선했습니다. 후반에 더 많이 맞힌 후보로 다시 바꾸지 않았습니다. 만의 자리만 균등하게 하나 고르면 후반 기대 횟수는 첫 2세트 0.1회, 첫 4세트 0.5회입니다.</p>'
            '<details><summary>계열별로 하나씩 고른 경우의 후반 평균</summary>'+
            table(["방식","선정된 계열 수","후반 4세트 평균 / 5번"],compare)+
            '<p>점수 조합은 48개 계열별 앞 구간 최고, 3·4단계는 계열별 앞 구간 5회 전부 적중한 후보 중 최소 번호를 사용했습니다. 48개 계열 중 3단계 3개, 4단계 9개 계열은 5회 전부를 맞힌 설정이 없었습니다. 모두 같은 5번의 기회를 공유하므로 추첨 표본 수가 늘어난 것은 아닙니다.</p></details>'
            '<p class="note">앞 네 자리의 생성법은 이미 345회까지를 보고 선정했습니다. 이 비교는 만의 자리 선택 과정만 시간순으로 분리한 진단입니다. 전체 생성기의 독립적인 미래 검증은 남아 있습니다.</p>')
def ledger(payload):
    group=payload['counts']
    rows=[]
    for name,label in [('blend-','단독·점수 조합'),('stage-','2단계 압축'),('votes-','순위 투표'),('cascade-','3단계 기본'),('expanded-','3단계 추가'),('cross-','3단계 교차'),('widths-','압축 개수 25종 추가'),('online','매회 갱신')]:
        data=read(name+('' if name=='online' else 'candidates')+'.csv')
        good=[r for r in data if r['both']=='1']
        best=max([int(r['four']) for r in good],default=0)
        view=[x for x in good if int(x['four'])==best]
        rows.append([label,str(best)+'회' if best else '없음',len(view),len({x['bits'] for x in view})])
    rows.append(['4단계 압축','10회',group['all'][0],group['all'][2]])
    return (table(["탐색 방식","동시 조건 최고","동률 설정 수","적중 회차 조합 수"],rows)+
            f'<p>4단계 10회 동률 {group["all"][0]}개 중 전체 1,376개 발급 번호와 순서가 서로 다른 경로는 {group["all"][1]}개입니다. 3단계 9회 동률 {group["nine"][0]}개 중 {group["nine"][1]}개가 서로 다른 경로입니다. 3단계에서 8회 이상 조건을 모든 변형에서 지킨 설정은 {payload["stableCount"]}개입니다.</p>'
            '<p>단계별 탐색 범위가 다릅니다. 3단계 교차는 8회 이상, 압축 개수 추가는 9회 이상, 4단계는 10회 일치만 찾았습니다. 사전 기준의 최다 적중 동률 대표는 가장 작은 번호입니다. 기간과 동점 변화에 강한 후보는 별도 진단입니다. 60개 매회 갱신 방식은 최고 4회였고 동시 조건을 충족하지 못했습니다.</p>'
            '<p>실험 기간은 약 1시간입니다. 이전 세 자리·네 자리 탐색을 포함해 이미 같은 회차에서 방식을 반복 선택했습니다. 새로운 추첨에서 따로 검증하기 전에는 이번 결과만으로 기존 생성 방식을 바꿀 근거가 충분하지 않습니다.</p>')
def fallback(payload):
    k=payload['order'][0]
    data=payload['cases'][k]['data'][16:]
    def hits(rows,j,n):
        return sum(row[j]>=n for row in rows)
    grades=[[str(8-n)+'등 이상',*[hits(data,j,n) for j in [1,2]]] for n in range(1,6)]
    trend=[[f'{18+i}~{99+i}회',*[hits(data[i:i+82],j,5) for j in [1,2]]] for i in range(0,328,82)]
    return (f'<h2>{k}번 · 18~345회</h2>'+table(['구분','첫 2세트','첫 4세트'],grades)+
            '<h2>구간별 3등 이상 횟수</h2>'+table(['기간','첫 2세트','첫 4세트'],trend)+
            '<p>회차와 후보를 직접 바꿔 보려면 브라우저에서 열어 주세요.</p>')
def write():
    start,stop=[datetime.datetime.fromisoformat(s.replace("Z","+00:00")) for s in Path("times.txt").read_text().splitlines()]
    assert (stop-start).total_seconds()==3600 and datetime.datetime.now(datetime.timezone.utc)>=stop
    raw=Path("selected.json").read_text()
    payload=json.loads(raw)
    css=Path("../78073164-tens-345/template.html.in").read_text().split("<style>")[1].split("</style>")[0]
    doc=Path("template.html.in").read_text()
    for key,val in dict(DATA=raw,SCRIPT=Path("view.js").read_text(),STYLE=css,CONTROL=trial_summary(),VALIDATION=validation(),LEDGER=ledger(payload),FALLBACK=fallback(payload)).items():
        assert doc.count("@@"+key+"@@")==1
        doc=doc.replace("@@"+key+"@@",val)
    assert "@@" not in doc
    with open("results.html","x") as out:
        out.write(doc)
    deps={
        "unified-500-345":"history.txt",
        "ending-only-345":"EndingSignals.java EndingLab.java Trend.java TrendReplay.java trend-paths.csv manifest.sha256",
        "ending-blends-345":"Fine.java Inputs.java Blend.java Trial.java extra-paths.csv",
        "78073164-tens-345":"Tens.java Run.java suffixes.csv template.html.in",
        "90621369-hundreds-345":"Fixed.java Features.java Replay.java forward.csv",
        "156236598-thousands-345":"Three.java Signals.java rounds.csv"}
    paths=sorted(p for p in Path().iterdir() if p.is_file() and not p.name.startswith("."))
    paths+=sorted(Path('..')/d/s for d,files in deps.items() for s in files.split())
    items=[hashlib.sha256(p.read_bytes()).hexdigest()+"  "+str(p) for p in paths]
    with open("manifest.sha256","x") as out:
        out.write("\n".join(items)+"\n")
    print(len(items),"manifest entries",len(doc),"characters")
if __name__=="__main__":
    write()
