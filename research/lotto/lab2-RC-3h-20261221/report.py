from grade import *
def csvdata(f):
    with (out/f).open(encoding='utf-8-sig') as file:return list(csv.DictReader(file))
def rates(x):return f'{float(x):.2%}'
def point(x):return f'{x*100:+.2f}%p'
def report():
    audit=read(out/'집계.json')
    for p,h in audit['files'].items():assert digest(p)==h,p
    base=read('base/frozen.json');v=read(slot(6))['choices']
    scanned=checked=0;steps=[];sub=[]
    for i in range(1,7):
        step=read(slot(i));batch=step['choices'];when=step['at'][11:19]
        a=sum(y['scanned'] for y in batch.values())
        b=sum(y['rechecked'] for y in batch.values())
        assert a==sum(1 for _ in open(f'records/scan{i}.jsonl'))
        assert b==sum(1 for _ in open(f'records/review{i}.jsonl'))
        scanned+=a;checked+=b
        steps.append([when,a,b,*[f"{max(batch[str(k)]['best']['score'] for k in group):.5f}" for group in (tiers[:4],tiers[4:])],sum(not y['improved'] for y in batch.values()) if i<6 else '종료'])
        for k in tiers:
            y=batch[str(k)];z=y['best']
            sub.append([i,when,ids[k],y['direction'],int(y['local']),y['scanned'],y['unique'],y['rechecked'],y['wave']['score'],z['score'],z['union'],z['upper'],z['three'],z['less'],y['gain'],('유지' if y['improved'] else '변경') if i<6 else '종료',rule(z['spec'])])
    output('30분점검.csv',['점검','시각','방식','시험 방향','직전 우수안 조정','설정','서로 다른 묶음 구성','재비교','이번 최고점','누적 최고점','합산 %','합산 4등 이상 %','합산 3등 이상 %','상위 범위 감소 묶음','점수 차이','다음 구간','설정값'],sub)
    rows={(x['방식'],int(x['기간']),x['반복']):x for x in csvdata('반복별비교.csv')}
    def item(k,w=150,g='기본 100개'):return rows[ids[k],w,g]
    def col(k,field,w=150,g='기본 100개'):return item(k,w,g)[field]
    def percentage(k,field,w=150,g='기본 100개'):return rates(col(k,field,w,g))
    def diff(k,r,field):return point(float(col(k,field))-float(col(r,field)))
    def win(group):return max(group,key=lambda k:priority(k,v[str(k)]['best']))
    direct=win(tiers[:4]);remade=win(tiers[4:])
    d=[];post=d.append
    def table(title,lines):
        post('| '+' | '.join(title)+' |');post('|'+'---|'*len(title))
        for line in lines:
            assert len(line)==len(title)
            post('| '+' | '.join(map(str,line))+' |')
        post('')
    post('# 실험실 2의 R5 유지 수와 C-보완 효과\n')
    post(f"한국 시각 {base['kst'][0][:19].replace('T',' ')} ~ {step['at'][11:19]} · 30분씩 6회 · 설정 {scanned:,}개 · 900묶음 재비교 {checked:,}개\n")
    post('R5-F52-6A와 직전 C-보완을 그대로 비교했다. RC는 R5에서 숫자만큼의 게임을 유지하고 나머지는 C-보완 10게임 중에서 골랐다. RA는 같은 수의 R5를 남긴 뒤 C 알고리즘으로 빈자리를 새로 채웠다. RC5와 RA5는 각각 5+5다. 실험실 1은 10번 원본·95998번 압축, 3은 2162번 6+4로 고정했다. 30게임 중 중복 조합은 없다.\n')
    post(f'당첨번호를 쓰지 않은 재비교에서 각 계열의 대표는 **{ids[direct]}**, **{ids[remade]}**였다. 다음 수치는 이미 여러 실험에 사용한 과거 회차를 다시 채점한 결과다. 미래 성과가 입증된 것은 아니다.\n')
    post('## 최근 150회 요약\n')
    post('자체는 실험실 2의 10게임에서 5등 이상이 나온 비율이다. 단독은 실험실 1·3 모두 실패하고 2만 맞힌 회차를 시드별로 센 뒤 평균했다. 합산은 30게임 중 하나 이상 당첨된 비율이다. 두 고정 방식이 같으므로 단독과 합산의 증감은 같은 효과다.\n')
    table(['방식','자체','단독 회차','합산','R5 대비 합산','C 대비 합산','4등 이상 게임','3등 이상 게임'],[[ids[k],percentage(k,'자체 당첨률'),col(k,'시드당 단독 당첨 회차'),percentage(k,'합산 당첨률'),diff(k,-1,'합산 당첨률'),diff(k,0,'합산 당첨률'),col(k,'실험실2 4등 이상'),col(k,'실험실2 3등 이상')] for k in keys])
    post('## 기간별 실험실 2의 당첨 게임 수\n')
    post('한 회차에 같은 100개 시드를 썼다. 시드는 생성의 반복일 뿐 추첨 표본은 각각 50·100·150회다. 등수는 실험실 2에 해당하는 누적 게임 수다. 3개 기간은 끝 회차가 같으므로 합산할 수 없다.\n')
    for w in periods:
        post(f'### 최근 {w}회 · {1256-w}~1255회 · 방식당 {w*1000:,}게임\n')
        table(['방식','자체','단독 평균','합산',*grades],[[ids[k],percentage(k,'자체 당첨률',w),col(k,'시드당 단독 당첨 회차',w),percentage(k,'합산 당첨률',w),*[col(k,f,w) for f in grades]] for k in keys])
    post('## 1·2등 출처\n')
    top=[x for x in csvdata('상위등수.csv') if 2101<=int(x['시드'])<=2200 and int(x['등수'])<=2]
    unique={}
    for x in top:
        key=tuple(x[q] for q in ['회차','시드','등수','원천','원래 위치'])
        unique.setdefault(key,[]).append(x['방식'])
    table(['회차','시드','등수','원천','원래 위치','해당 방식'],[[*t,', '.join(z)] for t,z in unique.items()])
    post('한 게임에서 1등인 본번호 조합은 8,145,060개 중 1개다. 2등은 다섯 번호가 맞고 나머지 한 번호가 보너스여야 하므로 확률은 6/8,145,060이다. 15만 게임의 기댓값은 각각 0.0184개와 0.1105개다. 같은 게임을 유지한 여러 후보의 적중은 별개의 발견으로 세지 않는다.\n')
    post('## 균등 추첨을 가정한 조합별 계산\n')
    post('각 회차·시드에서 8,145,060가지 본번호 중 적어도 한 게임이 조건을 충족하는 비율을 구하고 평균했다. 3등 이상은 본번호를 5개 이상 맞히는 경우로 보너스에 상관없다. 1등은 서로 다른 10게임이라면 모두 동일하다.\n')
    table(['방식','자체 5등 이상','단독','합산','합산 4등 이상','합산 3등 이상','겹침 완화 묶음'],[[ids[k],*[f'{float(col(k,f)):.6%}' for f in ['자체 계산 확률','단독 계산 확률','합산 계산 확률','합산 4등 이상 확률','합산 3등 이상 확률']],col(k,'번호 겹침 조건 완화')] for k in keys])
    post('겹침 완화는 R5 유지 수를 지키면서 C에서 필요한 게임을 모두 가져오려면 같은 번호 두 개 이상을 공유하는 게임 쌍을 허용해야 했던 묶음이다. 한 게임 전체의 중복 허용은 없다.\n')
    post('## 150회 합산 차이의 불확실성\n')
    post('시드별 결과를 회차 안에서 평균하고 회차별 짝지은 차이를 사용했다. 보정은 8개 후보 × 2개 기준 × 3개 기간 × 3개 지표에 대한 Bonferroni 정규근사다. 이전 연구에서 같은 회차를 여러 번 본 효과까지 제거하지는 못한다.\n')
    inter=[x for x in csvdata('회차차이.csv') if x['기간']=='150' and x['지표']=='합산·단독 당첨률']
    table(['방식','기준','차이 %p','95% 구간','보정 구간','5회 묶음 재표집'],[[x['후보'],x['비교'],f"{float(x['차이 %p']):+.2f}",*[f"{float(x[h+' 하한']):+.2f} ~ {float(x[h+' 상한']):+.2f}" for h in ['95%','144개 보정','5회 재표집']]] for x in inter])
    post('## 반복을 바꿨을 때의 합산 당첨률\n')
    table(['방식','최근 150회 기본 시드 100개','최근 150회 추가 시드 10개','955~1104회 시드 16개','최근 150회 단일 시드 2101'],[[ids[k],*[percentage(k,'합산 당첨률',150,g) for g in ['기본 100개','보조 10개','이전 16개','단일 2101']]] for k in keys])
    post('## 탐색과 30분 점검\n')
    post('655~804회에서 설정을 탐색하고 805~954회에서 재비교했다. 3등 이상을 맞힐 수 있는 조합 수가 줄어드는 묶음이 적은 설정을 우선했다. 다음으로 합산 5등 이상과 합산 4등 이상의 범위가 R5 대비 얼마나 커졌는지 상대 증가율을 반반씩 반영했다. 점수가 0.02점 이상 오르지 않으면 해당 유지 수의 다음 탐색 방법을 바꿨다.\n')
    table(['점검 시각','설정','재비교','RC 최고점','RA 최고점','방향 변경 수'],steps)
    post(f"최종 설정을 고정한 뒤 955~1104회 및 1106~1255회를 채점했다. 실험실 2의 R5와 C-보완 집계는 이전 표와 일치했다. 혼합안별 152묶음은 전수 열거로 계산을 대조했다. 상위 적중과 경계 회차 등을 포함한 {audit['checked']:,}게임을 집합 연산으로 다시 확인했다. 실험 파일만 생성했다. 앱에는 적용하지 않았다.\n")
    post('기본비교.csv에 합산 30게임의 등수별 개수도 있다. 반복별비교.csv에 단일·추가·이전 시드 결과를, 단일시드단독회차.csv에 2101번 시드의 회차를, 상위등수.csv에 모든 3등 이상 게임 출처를 남겼다. C-보완의 설정은 base/case.txt에, 혼합안의 최종 설정은 records/locked.json에 보존했다.\n')
    report=out/'결과.md'
    with report.open('x') as f:f.write('\n'.join(d))
    files=[p for p in Path('.').rglob('*') if p.is_file() and p.name!='종료기록.json' and not p.name.endswith('.part')]
    save(out/'종료기록.json',dict(start=base['start'],end=base['end'],at=clock(time.time()),scanned=scanned,reviewed=checked,rc=ids[direct],ra=ids[remade],files={str(p):digest(p) for p in files}))
    print(steps,ids[direct],ids[remade])
if __name__=='__main__':report()
