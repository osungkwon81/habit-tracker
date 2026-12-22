from grade import *
from side import extra_slot,desc
def side_check(i):
    v=read(extra_slot(i));b=v['best']
    assert v['i']==i and dt.datetime.fromisoformat(v['at']).timestamp()>=start+1800*i
    scans=[json.loads(line) for line in open(f'records/cscan{i}.jsonl')]
    tests=[json.loads(line) for line in open(f'records/creview{i}.jsonl')]
    specs={tuple(q['spec']) for q in scans}
    assert len(specs)==len(scans)==v['scanned'] and len(tests)==v['rechecked']
    assert all(tuple(q['spec']) in specs and q['n']==900 for q in tests)
    assert len(set(q['sig'] for q in scans))==v['unique'] and max(tests,key=lambda q:priority(0,q))==v['wave']
    prev=read(extra_slot(i-1))['best'] if i>10 else max((a['best'] for a in read(slot(9))['choices'].values()),key=lambda q:priority(0,q))
    assert v['gain']==b['union']-prev['union'] and v['improved']==(v['gain']>=.01)
    assert v['branch']==(0 if i==10 else read(extra_slot(i-1))['next'])
    return [i,v['at'][11:19],ids[4],v['direction'],v['scanned'],v['unique'],v['rechecked'],b['own'],b['union'],b['extra'],b['upper'],v['gain'],'종료' if i==12 else '세부 조정' if v['improved'] else desc[v['next']]]
def review(i):
    record=read(slot(i));cur=record['choices']
    assert record['i']==i and dt.datetime.fromisoformat(record['at']).timestamp()>=start+i*1800
    old=read(slot(i-1))['choices'] if i>1 else None
    sampled={k:set() for k in tiers};distinct={k:set() for k in tiers};reviewed={k:[] for k in tiers}
    with open(f'records/scan{i}.jsonl') as f:
        for line in f:
            k,v=json.loads(line);s=tuple(v['spec'])
            assert s[0]==cur[str(k)]['branch'] and v['n']==150 and s not in sampled[k]
            sampled[k].add(s);distinct[k].add(v['sig'])
    with open(f'records/review{i}.jsonl') as f:
        for line in f:
            k,v=json.loads(line)
            assert tuple(v['spec']) in sampled[k] and v['n']==900
            reviewed[k].append(v)
    rows=[]
    for k in tiers:
        z=cur[str(k)];w=z['wave'];v=z['best']
        prev=old[str(k)]['best'] if old else read('records/baseline.json')
        assert z['branch']==(old[str(k)]['next'] if old else 0)
        assert len(sampled[k])==z['scanned'] and len(reviewed[k])==z['rechecked'] and len(distinct[k])==z['unique']
        assert w==max(reviewed[k],key=lambda t:priority(k,t))
        assert v==(max([prev,w],key=lambda t:priority(k,t)) if old else w)
        assert priority(k,v)[0]-priority(k,prev)[0]==z['gain'] and (z['gain']>=.01)==z['improved']
        assert z['next']==(z['branch'] if z['improved'] else (z['branch']+1)%12)
        action='종료' if i==12 else ('세부 조정' if z['improved'] else topic(k,z['next']))
        rows.append([i,record['at'][11:19],ids[k],z['direction'],z['scanned'],z['unique'],z['rechecked'],v['own'],v['union'],v['extra'],v['upper'],z['gain'],action])
    return rows
def lines(name):
    with (out/name).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def pct(x):return f'{float(x)*100:.2f}%'
def delta(x,y):return f'{(float(x)-float(y))*100:+.2f}%p'
def report():
    meta=read(out/'집계.json')
    assert meta['lock']==digest('records/locked.json')
    for f,h in meta['files'].items():assert digest(f)==h
    assert meta['extra']==digest('records/c-lock.json')
    bytime=[review(i)+([side_check(i)] if i>=10 else []) for i in range(1,13)]
    audit=sum(bytime,[])
    output('30분점검.csv',['점검','한국 시각','계열','방법','탐색','1차 같은 출력 제거 후','재비교','최고안 자체 %','합산 %','단독 %','합산 4등 이상 %','점수 변화 %p','다음 방향'],audit)
    scanned=sum(r[4] for r in audit);tested=sum(r[6] for r in audit)
    data={(r[0],int(r[2]),r[1]):r for r in lines('반복별비교.csv')}
    q=lambda k,w=150,t='기본 100개':data[ids[k],w,t]
    splits=lines('구간별.csv');ci=lines('회차차이.csv')
    text=[];write=text.append
    def table(cols,rows):
        write('| '+' | '.join(cols)+' |');write('|'+'---|'*len(cols))
        for r in rows:
            assert len(r)==len(cols)
            write('| '+' | '.join(str(x) for x in r)+' |')
        write('')
    write('# 실험실 2 개선안과 새 설계 비교\n')
    write(f"한국 시각 {clock(start)[:19].replace('T',' ')} ~ {clock(start+21600)[:19].replace('T',' ')} · 30분 단위 12회 · {scanned:,}개 설정 탐색 · {tested:,}개 재비교\n")
    write('실험실 1은 10번 원본·95998번 압축, 실험실 3은 2162번 6+4로 고정했다. 회차와 시드마다 1·3·2 순서로 각 10게임을 확보했다. 다른 방식이 사용한 조합은 제외했다. 2의 현행 비교 대상은 R5-F52-6A다.\n')
    write('실험실 2가 한 게임이라도 5등 이상을 맞히면 자체 당첨, 1·3이 모두 실패하고 2가 맞히면 단독 당첨이다. 합산은 세 방식 중 하나라도 당첨되는 경우다. 고정된 20게임에 단독 당첨을 더하면 합산이 된다.\n')
    write('## 최근 150회 핵심 결과\n')
    table(['방식','자체','단독 묶음','평균 단독 회차','합산','합산 차이','4등 이상 게임','3등 이상 게임'],[[ids[k],pct(q(k)[7]),q(k)[13],f"{float(q(k)[14]):.2f}",pct(q(k)[17]),delta(q(k)[17],q(-1)[17]),q(k)[23],q(k)[24]] for k in keys])
    write('구간별로 100개의 시드를 같은 비중으로 적용했다. 평균 단독 회차는 단독 당첨 묶음을 100으로 나눈 수치다. 15,000개의 묶음은 같은 150회 추첨을 반복한 결과다. 미래 추첨이나 실제 구매 기록과 구분한다.\n')
    write('## 50·100·150회 비교\n')
    for w in periods:
        write(f'### {1256-w}~1255회 · {w*100:,}묶음\n')
        table(['방식','자체','단독 회차 평균','합산','5등','4등','3등','2등','1등'],[[ids[k],pct(q(k,w)[7]),f"{float(q(k,w)[14]):.2f}",pct(q(k,w)[17]),*q(k,w)[8:13]] for k in keys])
    write('위의 등수는 실험실 2의 10게임에서 나온 개수다. 합산 30게임의 등수별 개수와 고정된 20게임의 당첨 묶음은 기본비교.csv에 있다. 세 기간은 겹치므로 결과를 합산하지 않는다.\n')
    write('## 한 회차에 한 묶음만 생성한 경우\n')
    write('첫 번째 시드 2101만 사용했다. 단독 당첨이 발생한 실제 회차 번호는 단일시드단독회차.csv에 남겼다.\n')
    table(['방식','50회 단독','100회 단독','150회 단독','150회 자체','150회 합산','150회 5 / 4 / 3 / 2 / 1등'],[[ids[k],*[q(k,w,'단일 2101')[13] for w in periods],pct(q(k,150,'단일 2101')[7]),pct(q(k,150,'단일 2101')[17]),' / '.join(q(k,150,'단일 2101')[8:13])] for k in keys])
    write('## 기간과 시드에 따른 합산 당첨률\n')
    table(['방식','1106~1155','1156~1205','1206~1255','955~1104 확인','1106~1255 추가 시드'],[[ids[k],*[pct(r[5]) for r in splits if r[0]==ids[k]],*[pct(q(k,150,t)[17]) for t in ['이전 16개','보조 10개']]] for k in keys])
    write('## 공정한 추첨에서의 계산 확률\n')
    write('본번호 조합 8,145,060개 중 각 묶음이 적어도 한 게임의 당첨으로 이어지는 경우의 수를 계산하고 평균했다. 단독은 합산 확률에서 1·3의 합산 확률을 뺀 값이다. 모두 서로 다른 30게임을 사용하므로 1등 확률은 30/8,145,060으로 동일하다. 당첨이 한 회에 몰리는 정도를 조절할 수 있어도 기대 당첨 게임 수는 변하지 않는다.\n')
    table(['방식','자체 5등 이상','단독','합산 5등 이상','합산 4등 이상','합산 3등 이상'],[[ids[k],*[f'{100*float(x):.6f}%' for x in q(k)[18:23]]] for k in keys])
    write('## 최근 150회 합산 차이의 불확실성\n')
    write('동일 회차의 시드별 평균으로 차이를 구했다. 단위는 %p다. 후보 5개 × 기간 3개 × 지표 3개로 보정했고 5회 단위 블록 재표집과 한 회씩 제외한 범위도 확인했다. 단독 당첨률 차이와 합산 차이는 수학적으로 같다.\n')
    table(['후보','차이','근사 95% 구간','45개 보정 구간','5회 단위 재표집','한 회차씩 제외'],[[r[0],f'{float(r[3]):+.2f}',*[f'{float(r[j]):+.2f} ~ {float(r[j+1]):+.2f}' for j in [4,6,8,10]]] for r in ci if r[1]=='150' and r[2].startswith('합산')])
    write('## 최종 방식\n')
    write('R은 R5의 12,000개 원본과 F52-6A의 우선순위에서 출발해 선발 방식을 바꾼다. N은 10게임의 번호 공유 구조를 정한 뒤 번호 위치를 바꿔 후보를 만든다. 두 계열 모두 실험실 1과 3에서 이미 쓴 번호와 번호쌍의 분포를 이용한다. 합산은 30게임 확률을, 균형은 10게임과 30게임 확률의 산술평균을 우선한다. 아래 복귀 수는 새 묶음을 만들 수 없어 현행을 사용한 건수다.\n')
    final=read(slot(12))['choices']
    extra=read(extra_slot(12))['best']
    write('C-보완은 9차 점검 뒤 추가한 별도 탐색안이다. 기존 20게임에서 적게 쓴 번호와 번호쌍을 우선해 새 10게임을 직접 채우고 조합 간 겹침을 줄였다. 후보 추가 시점까지 최근 실제 당첨 결과는 채점하지 않았다.\n')
    table(['후보','최종 방법','재비교 자체 %','재비교 합산 %','최근 15,000묶음 복귀'],[[ids[k],topic(k,final[str(k)]['best']['spec'][0]),f"{final[str(k)]['best']['own']:.4f}",f"{final[str(k)]['best']['union']:.4f}",q(k)[27]] for k in tiers]+[[ids[4],desc[extra['spec'][0]],f"{extra['own']:.4f}",f"{extra['union']:.4f}",q(4)[27]]])
    write('## 점검 기록\n')
    write('직전까지의 자료로 만든 회차별 표본을 사용했다. 655~804회 탐색, 805~954회 재비교에서는 해당 회차 당첨번호를 채점에 쓰지 않았다. 최고 점수 변화가 0.01%p에 못 미치면 해당 계열의 방법을 바꾸었다. 설정 고정 후 955~1104회 시드 2001~2016, 1106~1255회 시드 2101~2200, 추가 3001~3010을 채점했다. 1105회는 채점 대상에서 빠졌다. 과거 연구에 사용한 회차라서 미래 성적을 입증하지 않는다.\n')
    table(['점검 시각','설정','재비교','R 합산 우선 %','N 합산 우선 %','C 보완 %','다음 구간 방법 변경 수'],[[v[0][1],sum(z[4] for z in v),sum(z[6] for z in v),f'{v[0][8]:.4f}',f'{v[2][8]:.4f}',f'{v[4][8]:.4f}' if len(v)>4 else '—',sum(z[12] not in ['세부 조정','종료'] for z in v)] for v in bytime])
    write('세부 방향은 30분점검.csv에, 최종 설정과 시드별 파일 해시는 records/locked.json에 저장했다. 실험실 2 후보는 앱에 자동 적용하지 않았다.')
    with (out/'결과.md').open('x') as f:f.write('\n'.join(text)+'\n')
    files=[Path(v) for v in ['실험계획.md','pin.sha256','search.sha256','references.sha256','third.sha256','data/set2.bin','reference.done','ThirdReference.kt','Reference.kt','search.py','publish.py','grade.py','report.py','inputs.hpp','prepare.cpp','contexts.py','methods.hpp','run.cpp','runner','logs/third-check']]
    files+=[*Path('records').glob('*.json*'),*out.glob('*.csv'),out/'결과.md',out/'집계.json']
    files+=[Path(v[f]) for v in read('records/locked.json')['files']+[read('records/c-lock.json')['file']] for f in ('path','log')]
    files+=[Path(f) for f in ['추가계획.md','extra.cpp','extra','side.py','extra.sha256']]
    save(out/'종료기록.json',dict(start=clock(start),end=clock(start+21600),complete=clock(time.time()),scanned=scanned,reviewed=tested,files={str(f):digest(f) for f in files}))
    print('done',clock(time.time()),scanned,tested)
if __name__=='__main__':report()
