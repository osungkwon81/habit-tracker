from judge import *

def inspect(i):
    d=read(slot(i));rows=[]
    assert d['i']==i and dt.datetime.fromisoformat(d['at']).timestamp()>=start+i*1800
    old=read(slot(i-1))['choices'] if i>1 else None
    comp=read('records/compare.json')
    seen={k:set() for k in tiers};unique={k:set() for k in tiers};tests={k:[] for k in tiers}
    with open(f'records/scan{i}.jsonl') as f:
        for line in f:
            k,z=json.loads(line);s=tuple(z['spec'])
            assert s not in seen[k] and s[0]==d['choices'][str(k)]['branch']
            seen[k].add(s);unique[k].add(z['sig'])
    with open(f'records/review{i}.jsonl') as f:
        for line in f:
            k,z=json.loads(line);assert tuple(z['spec']) in seen[k]
            tests[k].append(z)
    for k in tiers:
        v=d['choices'][str(k)];b=v['best'];w=v['wave']
        assert len(tests[k])==v['rechecked'] and len(seen[k])==v['scanned'] and len(unique[k])==v['unique']
        assert w==max(tests[k],key=priority)
        prior=old[str(k)]['best'] if old else comp['t' if k==1 else 'ht0']
        assert b==(max([prior,w],key=priority) if old else w)
        assert (v['dp'],v['dg'],v['better'])==progress(b,prior)
        assert v['branch']==(old[str(k)]['next'] if old else 0)
        action='종료' if i==6 else '세부 조정' if v['better'] else directions[v['next']]
        wording={directions[4]:'다른 유형에서 한 게임을 가져와 비교',directions[5]:'교체 위치를 흔들고 남은 한 게임의 한 번호 교환'} if k==2 else {}
        rows.append([i,d['at'][11:19],names[k],wording.get(v['direction'],v['direction']),v['scanned'],v['unique'],v['rechecked'],b['p5'],b['p4'],b['p3'],b['full'],v['dp'],v['dg'],wording.get(action,action)])
    return rows
def lines(f):
    with (out/f).open(encoding='utf-8-sig') as src:return list(csv.reader(src))[1:]
def pct(t):return f'{float(t)*100:.2f}%'
def prob(t,n=5):return f'{float(t)*100:.{n}f}%'
def change(l,r):return f'{(float(l)-float(r))*100:+.3f}%p'
def report():
    meta=read(out/'집계.json')
    assert digest('records/locked.json')==meta['lock']
    for f,h in meta['files'].items():assert digest(f)==h
    audit=sum([inspect(i) for i in range(1,7)],[])
    output('30분점검.csv',['점검','한국 시각','결합안','탐색 방법','설정 수','1차 결과 중복 제거 후','재비교','5등 이상 %','4등 이상 %','3등 이상 %','3등 이상 범위 최대 도달 묶음','5등 이상 변화 %p','3등 이상 범위 평균 증가','다음 조치'],audit)
    scans=sum(r[4] for r in audit);reviews=sum(r[6] for r in audit)
    data={(r[0],r[1],int(r[2])):r for r in lines('반복별비교.csv')}
    q=lambda k,w=150,t='기본 100개':data[k,t,w]
    chunks=lines('구간별.csv')
    pres={r[0]:r for r in lines('당첨보존.csv') if r[1]=='150'}
    text=[];write=text.append
    def table(head,rows):
        write('| '+' | '.join(head)+' |')
        write('|'+'---|'*len(head))
        for row in rows:
            assert len(row)==len(head)
            write('| '+' | '.join(str(v) for v in row)+' |')
        write('')
    write('# H27과 T27 고정의 결합 실험\n')
    write(f'{clock(start)[:10]} 한국 시각 {clock(start)[11:19]}~{clock(start+10800)[11:19]} · 30분마다 여섯 차례 점검 · {scans:,}개 설정 탐색 · {reviews:,}개 재비교\n')
    b=q('HT27');h=q('H27');t=q('T27 고정')
    write(f"주 비교안 HT27의 최근 150회 모의 당첨률은 **{pct(b[7])}**다. H27 대비 {change(b[7],h[7])}, T27 고정 대비 {change(b[7],t[7])}였다. 3등 이상은 {b[14]}게임으로 H27 대비 {int(b[14])-int(h[14]):+d}, T27 고정 대비 {int(b[14])-int(t[14]):+d}게임이다.\n")
    write('세 유형에서 각 10게임을 만든 A를 기준으로 유형당 한 게임씩 바꿔 27게임을 보존했다. 각 방식은 매회 동일 시드 100개로 30게임 묶음을 만들었다. 한 게임이라도 5등 이상이면 당첨 묶음 한 개로 센다. 과거에 같은 회차를 여러 번 생성한 결과로, 독립적인 추첨은 150회다.\n')
    table(['방식','최근 50회','최근 100회','최근 150회','당첨 묶음 / 15,000','150회 4등 이상','150회 3등 이상'],[[k,*[pct(q(k,w)[7]) for w in periods],q(k)[6],q(k)[13],q(k)[14]] for k in keys])
    write('## 등수별 게임 수\n')
    write('각 칸은 5등 / 4등 / 3등 / 2등 / 1등 순서다. 50회·100회·150회는 각각 15만·30만·45만 게임이다.\n')
    table(['방식','1206~1255회','1156~1255회','1106~1255회'],[[k,*[' / '.join(q(k,w)[8:13]) for w in periods]] for k in keys])
    write('## 3등 이상이 나온 게임의 출처\n')
    write('원본은 A에서 만든 30게임이다. 같은 회차·시드에서 원본과 번호가 전부 일치한 게임을 보존으로 계산했다. 한 회차에 여러 시드에서 당첨된 3등 이상 게임은 모두 개수에 포함했다. 상위등수.csv에 회차·시드와 H27·T27 고정에서 나온 게임 여부를 기록했다.\n')
    table(['방식','A에서 보존','A에서 사라짐','교체 후 새 당첨','합계','당첨 회차 수¹'],[[k,pres[k][17],int(q('A')[14])-int(pres[k][17]),pres[k][18],q(k)[14],len({row[2] for row in lines('상위등수.csv') if row[0]==k})] for k in keys])
    write('¹ 100개 시드 중 하나라도 3등 이상이 나온 회차 수로, 30게임 한 묶음의 당첨률과 구분한다.\n')
    write('## 서로 겹치지 않는 50회 구간과 반복 생성 확인\n')
    table(['방식','1106~1155회','1156~1205회','1206~1255회','955~1104회 확인','최근 150회 추가 시드'],[[k,*[pct(z[3]) for z in chunks if z[0]==k],*[pct(q(k,150,t)[7])+' · '+q(k,150,t)[14]+'게임' for t in ['확인 16개','추가 10개']]] for k in keys])
    write('끝 두 열은 5등 이상 당첨률과 3등 이상 게임 수다. 955~1104회는 시드 2001~2016을 사용했고 최근 150회는 주 비교 시드 2101~2200에 더해 3001~3010으로 민감도를 확인했다. 다른 기간과 시드의 개수는 표본 크기가 서로 다르다.\n')
    write('## 공정한 추첨에서 한 묶음이 당첨될 계산 확률\n')
    write('매 묶음의 본번호 8,145,060개 조합 중 해당 등수 이상을 한 번이라도 맞힐 수 있는 범위를 계산해 평균했다. 30게임은 모두 달라서 1등 확률은 30/8,145,060으로 같다. 한 게임의 3등 이상 범위는 본번호 6개 일치 1개와 5개 일치 234개다. 서로 겹치지 않는 30게임의 3등 이상 범위 상한은 7,050개다. 묶음에서 적어도 하나 당첨될 확률은 바뀔 수 있지만 기대 당첨 게임 수는 모든 방식에서 같다.\n')
    table(['방식','5등 이상','4등 이상','3등 이상','3등 이상 상한 도달 / 15,000'],[[k,prob(q(k)[17]),prob(q(k)[18]),prob(q(k)[19],8),q(k)[20]] for k in keys])
    write('## 결합 방식\n')
    write('- A는 균형형 G6 I09-03, 실험실1 10번+95998번, 실험실2 R5-F52-6A다. H27은 이전 실험에서 세 유형당 한 게임씩 조정한 방식이다. T27 고정과 T29 고정은 D의 최근 성적에 따른 조정을 끄고 3게임 또는 1게임을 교체한 방식이다.')
    write('- HT0는 회차와 시드별로 H27과 T27 고정 중 3등 이상 범위가 큰 쪽 전체를 사용한다. 같으면 5등 이상, 4등 이상 순서로 정한다.')
    write('- HT27은 두 방식에서 교체할 위치와 번호를 가져와 새로 구성하고 같은 순서로 HT0와 비교한다. HT27T는 T27 고정의 교체 게임을 최소 하나 유지하고 T27 고정과 비교한다.')
    write('- HT27B는 H27과 T27 고정에서 만든 교체 게임을 각각 최소 하나 남기려고 시도한다. 3등 이상 범위가 HT0보다 줄거나 A의 세 범위 중 하나라도 줄면 HT0로 돌아간다. 다른 결합안에서는 비교 대상보다 우수한 경우에만 새 결합을 채택한다.\n')
    table(['방식','새 결합 채택','기존 후보 사용','양쪽 교체 게임을 모두 사용한 묶음'],[[r[0],r[1],r[2],r[7]] for r in lines('결합내역.csv')])
    write('## 회차별 차이와 불확실성\n')
    write('주 비교안 HT27의 최근 150회 당첨 묶음 비율에서 각 대조 방식의 비율을 뺀 값이다. 회차별로 시드 100개를 먼저 평균한 다음 회차를 동일한 가중치로 계산했다. 단위는 %p다. 후보 3개 × 대조 5개 × 기간 3개 × 기준 2개에 대해 보정했다. 희귀 당첨의 구간은 근사치이며 5회 단위 재표집 결과와 한 회차씩 제외한 차이도 CSV에 기록했다.\n')
    table(['기준','비교 대상','차이','근사 95% 구간','90개 비교 보정'],[[z[3],z[1],f'{float(z[4]):+.4f}',*[f'{float(z[j]):+.4f} ~ {float(z[j+1]):+.4f}' for j in [5,7]]] for z in lines('회차차이.csv') if z[0]=='HT27' and z[2]=='150'])
    write('## 30분별 점검\n')
    write('각 회차 직전까지의 자료로 생성한 입력을 사용했다. 655~804회 탐색, 805~954회 재비교 단계에서는 당첨번호를 읽지 않았다. 3등 이상 범위를 최우선으로 두고 동률일 때 5등 이상, 4등 이상 순서로 비교했다. 같은 방향을 유지할 기준은 5등 이상 확률 +0.01%p 또는 5등 이상 하락 없이 3등 이상 범위 +0.01개였다. 1105회는 채점에서 제외했다.\n')
    table(['점검 시각','설정 수','재비교','HT27 방법','HT27 5등 이상','다음 방향'],[[audit[j][1],sum(r[4] for r in audit[j:j+3]),sum(r[6] for r in audit[j:j+3]),audit[j][3],f'{audit[j][7]:.5f}%',audit[j][13]] for j in range(0,18,3)])
    write('모든 후보의 점검 상세는 30분점검.csv에, 이전 설정은 base/plan.json에, 최종 설정과 해시는 records/locked.json에 남겼다. 과거 실험에 사용된 자료라서 실제 미래 성적을 입증하지 않는다. 앱과 기기에는 적용하지 않았다.')
    with (out/'결과.md').open('x') as f:f.write('\n'.join(text)+'\n')
    fixed=read('records/locked.json')
    files=[Path(line.split()[1]) for line in Path('source.sha256').read_text().splitlines()]
    files+=[Path(f) for f in ['publish.py','judge.py','report.py','source.sha256']]
    files+=[*Path('records').glob('*.json*'),out/'결과.md',out/'집계.json',*out.glob('*.csv')]
    files+=[Path(row[key]) for row in fixed['files'] for key in ['file','log']]
    save(out/'종료기록.json',dict(start=clock(start),end=clock(start+10800),closed=clock(time.time()),scans=scans,reviewed=reviews,files={str(f):digest(f) for f in files}))
    print(clock(time.time()),scans,reviews)
if __name__=='__main__':report()
