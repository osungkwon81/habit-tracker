from assess import *
def readrows(file):
    with (out/file).open(encoding='utf-8-sig') as fp:return list(csv.reader(fp))[1:]
def close():
    delivery=fromfile(out/'분석기록.json')
    for k,d in delivery['tables'].items():assert sha(k)==d
    checkpoints=[];stamps=[];design=[]
    for n in range(1,19):
        record=fromfile(item(n))
        t=int(datetime.fromisoformat(record['closed']).timestamp())
        stamps.append(t)
        for a,block in record['arms'].items():
            w=block['winner']
            if n<=12:
                assert sum(1 for _ in open(f'records/{n:02}{a}.tsv'))==block['scanned']
                assert sum(1 for _ in open(f'records/{n:02}{a}-validated.jsonl'))==block['promoted']
                assert block['improved']==(block['gain']>=.02)
            else:assert block['improved']==(block['added']>=100)
            action=('다음 단계' if n in [6,12] else '종료' if n==18 else '심화' if block['improved'] else '전환')
            checkpoints.append([n,record['stage'],a,record['closed'],block['topic'],block['scanned'],block.get('unique_scan',''),block.get('promoted',''),w['chance'],block['gain'],action,string(w['spec'])])
            if 'check' in block:design.append([record['stage'],a,block['check']])
        for a in 'ABF':
            if 'check_'+a in record:design.append([record['stage'],a,record['check_'+a]])
    assert stamps[-1]-start>=32400
    assert len(checkpoints)==24
    export('30분점검.csv',['구간','단계','방식','시각','방향','평가 수','서로 다른 출력 지문','재비교 수','누적 최고 확률 %','차이 %p','다음','설정 또는 배치'],checkpoints)
    export('단계별확인.csv',['단계','방식','확인 시작','확인 끝','정확한 확률 %','관측 당첨률 %','5등','4등','3등','2등','1등'],[[s,a,655 if s==1 else 955,804 if s==1 else 1104,r['chance'],r['observed'],*r['grades']] for s,a,r in design])
    rows=readrows('기간별비교.csv');assert len(rows)==81
    sel={(v[0][0],int(v[2])):v for v in rows if v[1]=='기본 100개'}
    ref={v[0][0]:v for v in readrows('묶음분석.csv')}
    ci=readrows('회차차이.csv')
    for r in rows:
        assert sum(map(int,r[8:13]))==int(r[13]) and int(r[6])<=int(r[13]) and abs(int(r[6])/int(r[5])-float(r[7]))<1e-12
    numbers=list(map(int,fromfile(item(18))['arms']['E']['winner']['spec']))
    assert len(set(numbers))==30 and max(numbers)<1<<45 and all(v.bit_count()==6 for v in numbers)
    assert max((x&y).bit_count() for x,y in combinations(numbers,2))<=1
    assert all(sum((x>>i)&1 for x in numbers)==4 for i in range(45))
    areas=fromfile(item(18))['arms']['E']['winner']['area']
    assert abs(float(sel['E',150][21])-areas/N)<1e-9
    groups=[sum(r[5] for r in checkpoints if r[1]==s) for s in [1,2,3]]
    sec=stamps[-1]-start
    hours=[stamp(t)[11:19] for t in [start,stamps[5],stamps[11],stamps[-1]]]
    def pct(v,d=2):return f'{float(v):.{d}%}'
    def pp(a,b):return 100*(float(sel[a,150][21])-float(sel[b,150][21]))
    def fmt(aa):return [f'{int(z):,}' for z in aa]
    lines=[]
    def note(t):lines.append(t.strip()+'\n')
    def show(head,body):
        t=['| '+' | '.join(head)+' |','|:---|'+'---:|'*(len(head)-1)]
        for row in body:
            assert len(row)==len(head),(row,head)
            t.append('| '+' | '.join(map(str,row))+' |')
        note('\n'.join(t))
    order='ABCDEFI'
    note(f"""# 매주 30게임, 어떻게 나누는 게 유리했나

2026년 12월 20일 한국 시각 {hours[0]}~{hours[3]} · 세 단계 · 30분 간격 18번 점검

**5등 이상이 한 번이라도 나오는 회차를 늘리려면 E가 이번 비교에서 가장 유리하다.** 30게임을 함께 설계한 뒤 10게임씩 세 묶음으로 표시해도, 5게임씩 여섯 묶음으로 표시해도 당첨 결과는 똑같다. 이미 고른 30게임의 구성이 중요하다.

현행 A와 신규 조합 B의 평균 당첨 확률 차이는 B 기준 {pp('B','A'):+.3f}%p였다. E와 A의 차이는 {pp('E','A'):+.3f}%p였다. E는 8,145,060가지 추첨 결과 중 {areas:,}가지에서 적어도 한 게임이 당첨됐다. 가능한 모든 30게임 배치 중 최고라는 증명은 하지 않았다.

**1등 확률은 모두 동일하다.** 공정한 추첨에서 서로 다른 30게임의 1등 확률은 30/8,145,060, 즉 271,502분의 1이다. 기대 당첨 게임 수도 30 × 194,130 / 8,145,060 ≈ {30*194130/N:.3f}게임으로 같다. 함께 당첨되던 게임이 서로 다른 추첨 결과에서 당첨되도록 배치하면 한 번 이상 당첨될 확률이 올라간다. 손익이 좋아진다는 근거로 볼 수는 없다.

## 실제 구입 방식을 비교하는 기준

- A는 앱의 균형형 G6 I09-03, 실험실1 10번+95998번, 실험실2 R5-F52-6A 각 10게임이다. 연구 자료의 생성 순서인 균형형, 실험실2, 실험실1 순으로 중복을 제외했다.
- B는 각 유형의 첫 5게임에 새 방식 세 가지를 5게임씩 더했다. 첫째는 미출현 간격과 순환 배치, 둘째는 출현 빈도에 따른 역순과 순위 구간별 배치, 셋째는 과거에 드물게 같이 나온 번호쌍을 활용한다. 같은 조합이 중복되면 다른 조합을 사용했다.
- C와 D는 A와 B에서 시작해 전체의 겹침을 줄이도록 번호를 바꾼다. 원래 30게임 중 그대로 남은 게임은 C 평균 {float(ref['C'][2]):.2f}개, D 평균 {float(ref['D'][2]):.2f}개였다. 같은 유형의 원래 추천을 그대로 사고 싶을 때는 A·B를 봐야 한다.
- E는 처음부터 30게임을 함께 만든다. 1~45를 각 네 번 사용하고 어느 두 게임도 두 번호 이상 공유하지 않는다. 추첨 결과를 사용하지 않고 구조를 고정한 다음, 회차와 시드별로 번호를 무작위로 치환한다. F는 전체에서 서로 다른 게임 30개를 균등 무작위로 선택한다.
- I는 2단계 중에 C와 D의 원래 번호가 거의 남지 않는 점을 보고 추가한 보조 비교다. B의 신규 15게임은 고정하고 A의 세 유형에서는 각 10게임 중 5개씩 다시 골랐다. 게임 안의 번호는 바꾸지 않았다.

## 이론상 당첨 확률과 과거 적중률

앞의 두 확률은 실제 생성된 30게임별로 가능한 모든 추첨 결과를 계산한 평균이다. 오른쪽 세 열은 해당 기간의 당첨번호를 대입한 적중률이다. 매회 100가지 시드를 같은 조건으로 적용하고 회차마다 같은 가중치를 줬다.""")
    show(['방식','5등 이상 확률','4등 이상 확률','최근 50회','최근 100회','최근 150회'],[[sel[k,150][0],pct(sel[k,150][21],4),pct(sel[k,150][22],4),*[pct(sel[k,w][7]) for w in (50,100,150)]] for k in order])
    note(f"""별도 확인으로 10게임을 6+4 구조로 세 번 독립 생성한 G는 {pct(sel['G',150][21],3)}, 한 묶음 안에서 번호가 겹치지 않는 5게임을 여섯 번 독립 생성한 H는 {pct(sel['H',150][21],3)}였다. 어느 쪽이 유리한지는 개별 유형과 묶음 사이의 실제 번호 구성에 따라 달라진다. A와 B는 구성 방식도 달라서 유형 수만의 효과를 분리할 수 없다.

## 등수별 당첨 게임 수

당첨 묶음은 30게임 중 적어도 하나가 5등 이상인 경우다. 등수는 게임별로 센다. 5개를 맞힌 게임에서 보너스 번호를 포함하면 2등, 아니면 3등이다. 최근 50회는 100회와 150회에 포함된다. 반복 가상 생성 결과이며 실제 구매가 아니다.""")
    for width in [50,100,150]:
        note(f'### {1256-width}~1255회 · 최근 {width}회 · 방식별 {width*100:,}묶음 · {width*3000:,}게임')
        show(['방식','당첨 묶음','당첨률','5등','4등','3등','2등','1등','4등 이상 묶음'],[[r[0],f'{int(r[6]):,}',pct(r[7]),*fmt(r[8:13]),f'{int(r[15]):,}'] for r in (sel[k,width] for k in order)])
    note('## 연속 당첨과 미당첨 기간\n\n최근 150회에서 시드별로 계산했다. 연속 당첨은 인접한 두 회차가 모두 당첨된 쌍의 횟수다. 세 회차를 내리 맞히면 두 쌍이다. 최장 기록은 각 시드에서 가장 길었던 기간의 중앙값이다.')
    show(['방식','1106~1155','1156~1205','1206~1255','연속 당첨 쌍 평균','최장 연속 당첨','최장 미당첨','여러 게임 동시 당첨률'],[[r[0],*[pct(y) for y in ref[k][4:7]],f'{int(r[17])/100:.2f}',r[18],r[19],pct(int(ref[k][7])/15000)] for k in order for r in [sel[k,150]]])
    note('## 반복 조건을 바꿨을 때\n\n첫 고정 시드 2101번만으로 매회 30게임씩 샀다고 가정한 경우와 별도 시드 10개를 사용한 경우다. 같은 150회 안에서 반복했으므로 실제 추첨 횟수는 늘지 않는다.')
    show(['방식','첫 시드 당첨 회차','첫 시드 5등','4등','3등','2등','1등','추가 10개 적중률'],[[r[0],r[6]+'/150',*fmt(r[8:13]),pct(next(a[7] for a in rows if a[0]==r[0] and a[2]=='150' and a[1]=='추가 10개'))] for k in order for r in rows if r[0][0]==k and r[2]=='150' and r[1]=='첫 고정 2101'])
    note('## 과거 적중률 차이의 불확실성\n\n최근 150회의 회차별 적중률 차이를 사용했다. 단위는 %p다. 6개 주 비교 방식의 15쌍과 3개 기간에 대한 45개 비교를 보정했다. 5회씩 묶어서 10,000번 다시 추출한 구간도 함께 제시한다. 이 값은 관측 적중률에 관한 것으로, 당첨 가능한 조합 수를 직접 센 값과는 구분한다.')
    show(['비교','평균 차이','95% 근사 구간','45개 보정 구간','5회 단위 재표집'],[[r[1][0]+' − '+r[2][0],f'{float(r[3]):+.2f}',*[f'{float(r[i]):+.2f} ~ {float(r[i+1]):+.2f}' for i in (4,6,8)]] for r in ci if r[0]=='150' and r[1][0]+r[2][0] in ['BA','CA','DB','DC','EA','EB','ED','FA']])
    note(f"""## 9시간 진행 기록

| 단계 | 한국 시각 | 범위 | 계산 수 |
|---|---|---|---:|
| 1 | {hours[0]}~{hours[1]} | 신규 세 방식 선정 | {groups[0]:,}개 설정 |
| 2 | {hours[1]}~{hours[2]} | 기존·신규 구성의 중복 조정 | {groups[1]:,}개 설정 |
| 3 | {hours[2]}~{hours[3]} | 당첨 이력에서 독립된 30게임 배치 | {groups[2]:,}회 평가 |

첫 30분에는 설계 준비와 실행 복구가 포함돼 있다. 00시 24분경 연결 중단으로 탐색이 약 1분 멈췄고 완료된 입력 9개와 후보 25개를 보존해 이어갔다. 경과 시간 기준 9시간이다. 중복 배치가 재평가될 수 있어 3단계의 횟수를 고유 설정 수로 세지 않았다.

1단계는 505~654회에서 탐색하고 655~804회에서 고정 후 확인했다. 2단계는 805~954회에서 탐색하고 955~1104회에서 확인했다. 초기 탐색은 한 시드로 수행하고 상위 후보는 매회 16가지 시드로 다시 비교했다. 각 30분마다 0.02%p 이상 개선되면 심화하고 이보다 작으면 다른 유형을 시도했다. 3단계는 정확한 당첨 범위가 100개 이상 증가할 때 심화했다. 이 기준은 시간을 배분하는 용도다. [30분 단위 기록](30분점검.csv)에서 확인할 수 있다.

최근 1106~1255회는 후보 설정을 고정한 뒤 채점했다. 1105회는 평가에서 제외했다. 과거 추첨 이력이 필요한 경우 직전 회차까지만 사용했다. 기본 시드는 2101~2200번, 추가 점검은 3001~3010번이다. 실험에 사용한 과거 회차에는 이전 연구에서 본 데이터가 포함되므로 독립적인 미래 성적을 확인한 것으로 해석하지 않는다.

## 검산 및 기록

당첨 범위는 어떤 게임의 세 번호도 포함하지 않는 본번호 조합의 수를 집계해 전체에서 뺐다. 3단계에서 두 게임 간 공통 번호가 최대 하나일 때는 동시 당첨 쌍·세 게임·네 게임의 수를 반영한 식을 사용했고 다른 방식으로 교차 확인했다. 각 구간의 최고 배치는 본번호 후보를 전부 열거해 대조했다. 4등 이상은 본번호 네 개, 3등 이상은 다섯 개부터 계산했다.

기본·보조 9개 방식에서 추가 시드를 포함해 {delivery['games']:,}게임의 중복과 등수를 확인했다. 상위 등수 및 표본을 번호 집합으로 따로 대조했다. 실험은 연구 폴더 안에서 진행했고 앱·휴대폰·구매 내역은 변경하지 않았다.

[전체 비교](기간별비교.csv) · [고정 후 이전 구간](단계별확인.csv) · [회차별 적중](회차별비교.csv) · [시드별 적중](시드별비교.csv) · [1·2등 기록](상위당첨.csv) · [차이의 불확실성](회차차이.csv) · [설계 원문](../설계.md)""")
    with (out/'결과.md').open('x') as f:f.write('\n'.join(lines))
    files=[f for f in out.iterdir() if f.is_file()]+list(Path('records').glob('*.json'))+list(Path('records').glob('*.tsv'))+[f for f in Path('.').iterdir() if f.suffix in ['.md','.sha256','.kt','.sh','.py','.cpp','.hpp']]
    save(out/'종료기록.json',dict(start=stamp(start),end=stamp(stamps[-1]),seconds=sec,created=stamp(time.time()),counts=groups,checkpoints=stamps,elapsedOffset=[t-start-1800*(i+1) for i,t in enumerate(stamps)],files={str(f):sha(f) for f in files}))
    print(groups,sec)
if __name__=='__main__':close()
