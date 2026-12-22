from judge import *

def audit_round(i):
    record=read(slot(i));values=record['choices'];rows=[]
    when=dt.datetime.fromisoformat(record['at']).timestamp()
    assert when>=start+i*1800 and record['i']==i
    prev=read(slot(i-1))['choices'] if i>1 else {}
    seen={k:set() for k in levels};ranked={k:[] for k in levels}
    with open(f'records/scan{i}.jsonl') as f:
        for line in f:
            k,x=json.loads(line);s=tuple(x['spec'])
            assert s[0]==values[str(k)]['branch'] and s not in seen[k] and x['rows']==150
            seen[k].add(s)
    with open(f'records/review{i}.jsonl') as f:
        for line in f:
            k,x=json.loads(line)
            assert tuple(x['spec']) in seen[k] and x['rows']==900
            ranked[k].append(x)
    for k in levels:
        z=values[str(k)];a=z['best']
        assert z['scanned']==len(seen[k]) and z['rechecked']==len(ranked[k])
        assert max(ranked[k],key=priority)==z['wave']
        old=prev[str(k)] if prev else None
        assert a==(max([z['wave'],old['best']],key=priority) if old else z['wave'])
        assert z['branch']==(old['next'] if old else 0)
        assert z['improved']==(z['gain']>=.02)
        follow='종료' if i==4 else ('세부 조정' if z['improved'] else directions[z['next']])
        rows.append([i,record['at'][11:19],names[k],z['topic'],z['scanned'],z['unique'],z['rechecked'],a['p5'],a['p4'],a['p3'],a['value'],z['gain'],follow])
    return rows

def data(f):
    with (out/f).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def percent(x):return f'{100*float(x):.2f}%'
def precision(x):return f'{100*float(x):.5f}%'
def diff(l,r):return f'{100*(float(l)-float(r)):+.3f}%p'
def sequence(row):return ' / '.join(row[8:13])
def report():
    meta=read(out/'집계.json')
    assert meta['lock']==digest('records/locked.json')
    for f,h in meta['files'].items():assert digest(f)==h
    checks=sum([audit_round(i) for i in range(1,5)],[])
    output('30분점검.csv',['점검','시각 KST','방식','탐색 방향','설정','초기 중복 제거','재비교','5등 이상 %','4등 이상 %','3등 이상 %','누적 최고점','점수 변화','다음 방향'],checks)
    scans=sum(row[4] for row in checks);tests=sum(row[6] for row in checks)
    fixed=read('records/locked.json')
    d={(r[0],r[1],int(r[2])):r for r in data('반복별비교.csv')}
    q=lambda k,w=150,rep='기본 100개':d[k,rep,w]
    def intervals(k,j,edge='5등 이상',width='150'):
        return next(r for r in data('회차차이.csv') if r[:4]==[width,edge,k,j])
    blocks=data('구간별비교.csv');keep=data('당첨보존.csv')
    text=[];line=text.append
    def table(header,rows):
        line('| '+' | '.join(header)+' |')
        line('|'+'---|'*len(header))
        for r in rows:
            assert len(r)==len(header)
            line('| '+' | '.join(str(v) for v in r)+' |')
        line('')
    line('# 원래 27~29게임을 유지하고 D의 흐름을 반영한 결과\n')
    line(f'{clock(start)[:10]} 한국 시각 {clock(start)[11:19]}~{clock(start+7200)[11:19]} · 30분 단위 네 번 · {scans:,}개 설정 탐색 · {tests:,}개 재비교\n')
    line('기존의 균형형·실험실1·실험실2 각 10게임을 합친 A에서 최대 3게임을 교체했다. 주 비교는 사전에 정한 T27이다. H27과 H29는 전 실험의 설정과 게임을 고정했다. D는 6가지 방식에서 각 5게임씩 만든 후 함께 조정한 기준이다.\n')
    a=q('T27');h=q('H27');b=q('A');f=q(flat('T27'))
    line(f"최근 150회 T27의 당첨률은 **{percent(a[7])}**다. A 대비 {diff(a[7],b[7])}, H27 대비 {diff(a[7],h[7])}였다. 4등 이상은 {a[21]}게임으로 A 대비 {int(a[21])-int(b[21]):+d}, H27 대비 {int(a[21])-int(h[21]):+d}게임이다. D의 과거 흐름 반영을 끄면 당첨률은 {percent(f[7])}, 4등 이상은 {f[21]}게임이었다.\n")
    line('## 한 게임 이상 5등에 당첨되거나 더 높은 등수를 받은 비율\n')
    line('모두 30게임씩 한 묶음이다. 회차마다 같은 100개 시드로 생성했다. 50회는 5,000묶음, 100회는 10,000묶음, 150회는 15,000묶음이다. 실제 독립 추첨은 최대 150회이고 같은 추첨을 여러 번 채점했다. 등수 개수는 당첨된 게임을 전부 센 값이다.\n')
    table(['방식','50회','100회','150회','150회 당첨 묶음','4등 이상 게임','3등 이상 게임'],[[k,*[percent(q(k,w)[7]) for w in periods],q(k)[6],*q(k)[21:23]] for k in ids])
    line('## 등수별 게임 수\n')
    table(['방식','1206~1255회','1156~1255회','1106~1255회'],[[k,*[sequence(q(k,w)) for w in periods]] for k in ids])
    line('각 칸은 왼쪽부터 5등 / 4등 / 3등 / 2등 / 1등 순서다. 1·2등이 같은 회차와 시드에서 원래 게임을 남긴 결과인지 상위등수.csv에 기록했다.\n')
    line('## 서로 겹치지 않는 최근 50회 구간\n')
    table(['방식','1106~1155회','1156~1205회','1206~1255회'],[[k,*[percent(z[4]) for z in blocks if z[0]==k]] for k in ids])
    line('## 30게임이 덮는 추첨 결과와 과거 성적\n')
    line('공정한 추첨을 가정해 각 30게임에 대해 본번호 조합 8,145,060개 중 한 게임이라도 해당 등수 이상인 결과의 비율을 구한 뒤 평균했다. 한 묶음에 당첨 게임이 여러 개여도 한 번만 센다. 모든 방식에서 30게임이 서로 달라 1등 확률은 30/8,145,060으로 같다. 과거 적중률의 움직임 자체가 미래 확률 상승을 뜻하지 않는다.\n')
    table(['방식','5등 이상 확률','4등 이상 확률','3등 이상 확률','955~1104회 적중률¹','1106~1255회 추가 시드²'],[[k,*map(precision,q(k)[15:18]),percent(q(k,150,'이전 16개')[7]),percent(q(k,150,'추가 10개')[7])] for k in ids])
    line('¹ 이전 구간 시드 2001~2016을 사용했다. ² 같은 최근 회차에 시드 3001~3010으로 새로 생성했다. 주요 비교 시드는 2101~2200이다. 다른 시드는 별도 추첨이 아니다.\n')
    line('## 기존 4등 이상 보존과 교체 효과\n')
    table(['방식','보존 게임 수','원래 4등 이상 유지','사라진 4등 이상','새 4등 이상','당첨으로 바뀐 묶음','미당첨으로 바뀐 묶음'],[[r[0],f"{float(q(r[0])[18]):.0f}",r[22],int(r[23])-int(r[22]),int(q(r[0])[21])-int(r[22]),*q(r[0])[19:21]] for r in keep if r[1]=='150' and r[0] in ids and r[0]!='D'])
    line('## D의 과거 성적 반영 효과\n')
    line('같은 D 게임을 활용하되 과거 5게임 단위 성적, 번호별 기록과 증감 신호만 끈 대조안과 짝지어 비교했다. 양수이면 흐름을 반영한 쪽이 높다.\n')
    table(['방식','50회 차이','100회 차이','150회 차이','150회 4등 이상 차이','150회 5등 이상 확률 차이'],[[k,*[diff(q(k,w)[7],q(flat(k),w)[7]) for w in periods],f"{int(q(k)[21])-int(q(flat(k))[21]):+d}",diff(q(k)[15],q(flat(k))[15])] for k in new])
    line('## 회차별 불확실성\n')
    line('각 회차에서 100개 시드의 당첨 비율 차이를 먼저 구한 뒤 회차별 동일 가중치를 적용했다. 150회 T27의 당첨률 차이와 근사 95% 구간을 %p 단위로 표시했다. 다중 비교는 후보 4개 × 대조 5개 × 기간 3개 × 기준 2개를 보정했다. 이전 실험에 쓰인 회차이므로 미래 검증은 남아 있다.\n')
    interval=[]
    for k in baseline+[flat('T27')]:
        r=intervals('T27',k)
        interval.append([k,f'{float(r[4]):+.2f}',*[f'{float(r[i]):+.2f} ~ {float(r[i+1]):+.2f}' for i in (5,7,9)]])
    table(['비교 대상','차이','95% 구간','120개 비교 보정','5회 단위 재표집'],interval)
    line('## 실험 방식과 30분별 판단\n')
    line('A는 균형형 G6 I09-03, 실험실1 10번+95998번, 실험실2 R5-F52-6A다. T27은 각 유형 9게임씩, T28은 서로 다른 두 유형에서 1게임씩 바꿔 28게임, T29는 전체에서 1게임만 바꿔 29게임을 유지했다. T27F는 각 유형의 첫 5게임을 보호해 27게임을 남겼다. 교체 후 기존 A보다 5등·4등·3등 이상을 덮는 본번호 조합 수가 각각 줄지 않는지도 확인했다. 이는 기존의 특정 당첨 게임을 모두 보존한다는 뜻은 아니다.\n')
    line('매회 직전까지의 D 성적만 사용했다. 505~654회부터 이력을 쌓고 655~804회에 탐색한 뒤 805~954회에 재비교했다. 1105회는 과거 입력으로만 사용했다. 각 기준에서 5등 이상 및 4등 이상 확률의 A 대비 상대 개선율을 같은 비중으로 평균했다. 이 점수가 직전 최고보다 0.02점 이상 높아지지 않으면 다음 구간의 방법을 바꿨다. 처리량은 장비와 설정별 연산량에 따라 다르다.\n')
    table(['점검 시각','설정','재비교','T27 최고점','T27 다음 방향'],[[checks[j][1],sum(r[4] for r in checks[j:j+4]),sum(r[6] for r in checks[j:j+4]),f'{checks[j][10]:.4f}',checks[j][12]] for j in range(0,16,4)])
    signals=['A 대비 당첨률 차이','앞뒤 절반의 D 당첨률 변화','A 대비 4등 이상 차이','당첨률 차이와 변화','당첨률·상위 등수·변화 종합','D 당첨률과 기준치의 차이']
    rules=[]
    for doc in fixed['files']:
        if doc['flat']:continue
        s=doc['spec'];k=names[doc['k']]
        count=np.fromfile(doc['file'],hd).reshape(126,150)['attempt'][main]
        rules.append([k,directions[s[0]],[8,16,26,50,64,100][s[1]],signals[s[2]],int((count>=3).sum())])
    table(['최종 후보','D 게임을 반영한 방법','직전 회차 수','신호','기본 15,000묶음 중 대체안 사용'],rules)
    line('H27·H29와 D의 이전 설정은 base/fixed.json에, 최종 설정과 자료 해시는 records/locked.json에 보존했다. 30분점검.csv와 반복별비교.csv에서 각 후보의 경로와 대조안 수치를 확인할 수 있다. 앱, 기기, 구매 기록에는 반영하지 않았다.')
    with (out/'결과.md').open('x') as dest:dest.write('\n'.join(text)+'\n')
    files=[Path(f) for f in ['pin.py','engine.cpp','engine','history.cpp','history','base.hpp','transfer.hpp','loop.py','publish.py','judge.py','report.py','실험계획.md','start.time','source.sha256','data/past.bin','base/fixed.json']]
    files+=[*Path('data').glob('*.sample'),*Path('records').glob('*.json*'),*out.glob('*.csv'),out/'집계.json',out/'결과.md']
    files+=[Path(r[c]) for r in fixed['files'] for c in ['file','log']]
    save(out/'종료기록.json',dict(start=clock(start),end=clock(start+7200),closed=clock(time.time()),scans=scans,reviews=tests,files={str(f):digest(f) for f in files}))
    print('closed',clock(time.time()),scans,tests)
if __name__=='__main__':report()
