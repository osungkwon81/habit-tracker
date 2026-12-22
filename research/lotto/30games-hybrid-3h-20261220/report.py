from judge import *
def rows(file):
    with (out/file).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def pretty(vals):return [f'{int(k):,}' for k in vals]
def pct(x,n=2):return f'{float(x):.{n}%}'
def build():
    audit=read(out/'집계.json')
    for k,v in audit['files'].items():assert digest(k)==v
    timeline=[];dates=[]
    for step in range(1,7):
        rec=read(state(step))
        dates.append(int(dt.datetime.fromisoformat(rec['end']).timestamp()))
        for k in tiers[:-1]:
            p=rec['tier'][str(k)];w=p['winner']
            assert p['improved']==(p['gain']>=.02)
            action='최종 고정' if step==6 else ('심화' if p['improved'] else '방향 변경')
            timeline.append([step,rec['end'],name[k],p['topic'],p['local'],p['scanned'],p['distinct'],p['checked'],w['p5'],w['p4'],w['p3'],w['sameGames'],p['gain'],action,textspec(w['spec'])])
        assert sum(1 for _ in open(f'runs/screen{step}.jsonl'))==sum(x[5] for x in timeline[-7:])
        assert sum(1 for _ in open(f'runs/confirm{step}.jsonl'))==sum(x[7] for x in timeline[-7:])
    assert len(timeline)==42 and dates[-1]>=start+10800
    output('30분점검.csv',['구간','시각','방식','방향','심화 여부','탐색 설정 수','구간 내 구별된 출력 수','재비교 수','최고 확률 %','4등 이상 확률 %','3등 이상 확률 %','평균 원본 수','상승 폭 %p','결정','설정'],timeline)
    order=['A',29,27,273,271,272,24,21,18,'D','E']
    codes={name[k]:k for k in order}
    table={(codes[x[0]],int(x[2])):x for x in rows('기본비교.csv')}
    preserved={(codes[x[0]],int(x[1])):x for x in rows('당첨보존.csv')}
    streak={codes[x[0]]:x for x in rows('구간별확인.csv')}
    before={(codes[x[0]],int(x[1])):x for x in rows('앞선300회.csv')}
    parts=rows('기간별비교.csv')
    controls={(codes[r[0]],r[1]):r for r in parts if r[2]=='150'}
    assert len(table)==len(preserved)==33 and len(parts)==99
    for (k,i),r in table.items():
        saved=preserved[k,i]
        assert all(int(a)==int(b)+int(c) for a,b,c in zip(r[8:13],saved[7:12],saved[17:22]))
        assert all(int(a)==int(b)+int(c) for a,b,c in zip(table['A',i][8:13],saved[7:12],saved[12:17]))
        assert int(r[6])==int(table['A',i][6])+int(r[20])-int(r[21])
    alltested=sum(r[5] for r in timeline);validated=sum(r[7] for r in timeline)
    report=[]
    def note(s):report.append(s.strip()+'\n')
    def grid(h,data):
        a=['| '+' | '.join(h)+' |','|:---|'+'---:|'*(len(h)-1)]
        for r in data:
            assert len(r)==len(h)
            a.append('| '+' | '.join(map(str,r))+' |')
        note('\n'.join(a))
    def diff(k,j,field):return 100*(float(table[k,150][field])-float(table[j,150][field]))
    h=table[27,150];q=preserved[27,150];a=table['A',150]
    note(f"""# 원래 30게임을 살리면서 당첨 회차 늘리기

2026년 12월 20일 한국 시각 {clock(start)[11:19]}~{clock(dates[-1])[11:19]} · 30분마다 6회 점검 · 설정 {alltested:,}개 탐색 · {validated:,}개 재비교

대표안 H27은 균형형·실험실1·실험실2에서 각 9게임 이상을 그대로 남기고 나머지 한 게임씩만 바꿀 수 있게 했다. 각 10게임이라는 유형별 수량은 같다. 최근 150회 모의 비교에서 기존 A보다 한 게임 이상 당첨된 묶음이 {int(h[6])-int(a[6]):+,}개였고, 평균 당첨 확률 차이는 {diff(27,'A',15):+.3f}%p였다.

**상위 등수 보존**을 따로 확인했다. A의 4등 이상 {q[23]}게임 중 H27에서 같은 번호로 유지한 것은 {q[22]}게임({pct(q[24])})이다. 새 조합에서 나온 4등 이상은 {sum(map(int,q[18:22]))}게임이다. 4등 이상이 가능한 추첨 결과 수와 특정 회차에 맞았던 번호의 보존은 구분해야 한다.

## 당첨 확률과 과거 적중률

30게임 중 하나 이상 5등에 들거나 더 높은 등수를 기록한 비율이다. 확률은 공정한 본번호 후보 8,145,060가지 중 당첨되는 범위를 생성한 묶음별로 정확히 계산한 평균이다. 최근 50·100·150회 열은 지난 당첨번호에 실제로 대입한 모의 적중률이다.""")
    grid(['방식','그대로 둔 게임 평균','5등 이상 확률','4등 이상 확률','최근 50회','최근 100회','최근 150회'],[[name[k],f'{float(r[18]):.2f}',pct(r[15],4),pct(r[16],4),*[pct(table[k,w][7]) for w in [50,100,150]]] for k in order for r in [table[k,150]]])
    note("""- A는 앱의 균형형 G6 I09-03, 실험실1 10번+95998번, 실험실2 R5-F52-6A 각 10게임이다. D는 지난 9시간 실험의 6가지 × 5게임 재조정, E는 전체 30게임 직접 설계다. 세 방식은 직전 실험과 동일한 시드별 게임을 고정했다.
- H29는 30게임 전체에서 한 게임만 조정한다. H27·24·21·18은 유형마다 최대 1·2·3·4게임을 각각 교체한다. 같은 유형 내에서도 겹침이 큰 게임을 먼저 바꿀 수 있다.
- H27F는 각 유형의 첫 5게임을 반드시 보호한다. H27N은 각 유형의 한 게임에서 번호 하나만 바꿀 수 있다. 이때 180칸 중 최소 177칸의 번호가 원래 게임에 남는다.
- E의 원리인 게임 간 겹침 축소와 번호 사용 횟수 조정을 적용한다. H27E는 세 번째 점검에서 별도로 고정한 보조안이다. 원본을 빼고 난 빈자리에 E의 배치를 치환해 후보를 만들고 추가 교환을 허용한다. E와 완전히 같은 모양을 강제하지 않는다.

## 등수별 게임 수

매 회차에 30게임을 100가지 시드로 모의 생성했다. 한 묶음에서 여러 게임이 당첨될 수 있다. 기간이 겹치므로 세 표를 합산하지 않는다. 당첨 게임은 실제 구매 기록과 구분한다.""")
    for w in [50,100,150]:
        note(f'### 최근 {w}회 · {1256-w}~1255회 · 각 {w*100:,}묶음 · {w*3000:,}게임')
        grid(['방식','당첨 묶음','당첨률','5등','4등','3등','2등','1등','4등 이상 묶음'],[[r[0],f'{int(r[6]):,}',pct(r[7]),*pretty(r[8:14])] for k in order for r in [table[k,w]]])
    note('## 기존 당첨 게임이 어디까지 남았나\n\n최근 150회, 같은 회차와 같은 시드의 A와 비교했다. 4등 이상 보존은 A의 실제 적중 게임 6개 번호가 새 30게임 안에 그대로 있는 경우다. 등수가 같아도 다른 게임이 대신 맞으면 새로 당첨된 게임으로 센다. 마지막 두 열은 묶음 단위다.')
    grid(['방식','기존 4등 이상 보존','보존율','4등 이상 탈락','새 4등 이상','기존 3·2·1등 보존','미당첨→당첨','당첨→미당첨'],[[name[k],p[22]+'/'+p[23],pct(p[24]),sum(map(int,p[13:17])),sum(map(int,p[18:22])),' / '.join(p[9:12]),*pretty(r[20:22])] for k in order for p,r in [(preserved[k,150],table[k,150])]])
    note('## 시기와 시드를 바꾼 결과\n\n최근 150회를 50회씩 나눴다. 첫 시드 한 개는 매회 30게임만 샀을 때의 한 가지 예시다. 추가 10개는 같은 추첨에서 생성 조건만 바꾼 결과다.')
    grid(['방식','1106~1155','1156~1205','1206~1255','첫 시드 당첨 회차','추가 시드 150회','연속 당첨 쌍 평균','최장 미당첨 중앙값'],[[name[k],*[pct(z) for z in streak[k][1:4]],controls[k,'단일 2101'][6]+'/150',pct(controls[k,'추가 10개'][7]),table[k,150][22],table[k,150][23]] for k in order])
    note('## 회차 단위 오차 범위\n\n최근 150회의 5등 이상 적중률을 A와 비교했다. 단위는 %p다. 시드 평균을 먼저 계산하고 추첨 회차를 동일 비중으로 집계했다. 8개 후보 × 3가지 대조 방식 × 3구간 × 2가지 등수 기준을 보정했다. 5개 회차를 묶어 10,000번 반복한 결과도 함께 확인했다.')
    grid(['방식','과거 차이','근사 95% 구간','144개 보정 구간','5회 단위 재표집'],[[r[2],f'{float(r[4]):+.2f}',*[f'{float(r[i]):+.2f} ~ {float(r[i+1]):+.2f}' for i in [5,7,9]]] for r in rows('회차차이.csv') if r[0]=='150' and r[1]=='5등 이상' and r[3]==name['A']])
    note(f"""## 검산과 한계

- 기존 번호 보존을 우선해 유형별 한 게임 교체를 주 비교안으로 정했다. 과거 특정 회차의 당첨번호를 알아야 가능한 선발은 하지 않았다. 505~654회에서 탐색하고 655~804회에서 6가지 시드로 상위 설정을 재비교했다. 30분마다 보존 수준별 최고 당첨 범위가 0.02%p 이상 늘면 심화했고 미달이면 방향을 바꿨다. 805~954회와 955~1104회는 별도 확인 구간이다.
- 1105회를 비워 두고 1106~1255회에서 2101~2200번 시드를 사용했다. 3001~3010번은 추가 점검이다. 최근 구간은 설정 고정 뒤 채점했다. 이전 연구에서 이미 확인한 구간이므로 독립적인 미래 평가로 해석할 수 없다. 여러 시드는 추첨 회차 수를 늘리지 않는다.
- 각 보존안은 묶음별 5등·4등·3등 이상 당첨 범위 중 하나라도 줄어들면 A로 복귀시켰다. 5개 일치하면 보너스 번호 포함 여부로 2·3등을 구분했다. 주 비교와 추가 시드 {audit['games']:,}게임에서 유효성, 등수, 원본 일치 여부를 계산했다. 이 중 {audit['checks']:,}게임은 번호를 풀어서 다시 대조했다. 보존안별 154묶음에는 가능한 본번호 전체를 직접 대입해 세 확률과 계산식이 일치하는지 확인했다. A·D·E의 3개 기간 당첨 수와 등수별 수치도 이전 보고서와 대조했다.
- 공정한 추첨에서 30게임이 서로 다르면 1등 확률은 271,502분의 1로 같다. 1게임 이상 당첨될 확률의 개선은 상위 등수나 기대 수익의 상승을 의미하지 않는다. 앱과 기기는 변경하지 않았다.

[30분 점검 기록](30분점검.csv) · [기간별 상세 표](기간별비교.csv) · [원래 당첨 게임 보존](당첨보존.csv) · [당첨 확률 확인](구간별확인.csv) · [이전 300회](앞선300회.csv) · [D·E 설정 원본](../base/DE.json)""")
    with (out/'결과.md').open('x') as f:f.write('\n'.join(report))
    files=[p for d in [Path('.'),out,Path('runs')] for p in d.iterdir() if p.is_file() and p.suffix in ['.json','.jsonl','.py','.md','.cpp','.hpp','.tsv','.sha256','.csv']]
    save(out/'종료기록.json',dict(start=clock(start),stop=clock(dates[-1]),seconds=dates[-1]-start,offsets=[t-start-1800*(i+1) for i,t in enumerate(dates)],count=alltested,rechecked=validated,done=clock(time.time()),files={str(p):digest(p) for p in files}))
    print(alltested,validated,dates[-1]-start)
if __name__=='__main__':build()
