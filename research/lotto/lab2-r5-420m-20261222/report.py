from grade import *
def get(file):
    with open(out/(file+'.csv'),encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def table(lines,headers,rows):
    lines.append('| '+' | '.join(headers)+' |')
    lines.append('|'+'---|'*len(headers))
    for r in rows:
        assert len(r)==len(headers)
        lines.append('| '+' | '.join(map(str,r))+' |')
    lines.append('')
def pct(x):return f'{float(x):.2f}%'
def report():
    audit=read(out/'집계.json')
    for name,h in audit['files'].items():assert digest(name)==h
    plan=read('records/plan.json');final=read('records/locked.json');best=final['best']
    leaders=read('records/leaders.json')
    steps=get('점검');scanned=sum(int(x['탐색 수']) for x in steps);reviewed=sum(int(x['재비교 수']) for x in steps)
    keys=list(final['review']);assert keys[0]==refid and len(keys)==15
    methods=dict(zip(keys,['현행']+titles))
    data={(r['설정'],int(r['기간']),r['시드']):r for r in get('보조비교')}
    def row(k,w=150,g='기본 100개'):return data[k,w,g]
    def val(k,c,w=150,g='기본 100개'):return float(row(k,w,g)[c])
    lines=[];post=lines.append
    post('# 실험실2 R5-F52-6A 집중 실험\n')
    post(f"한국 시각 {plan['kst'][0][:19].replace('T',' ')} ~ {plan['kst'][1][:19].replace('T',' ')} · 30분씩 14회 · {scanned:,}개 설정 탐색 · {reviewed:,}개 재비교\n")
    post(f"최근 회차 채점 전 선택한 후보는 **{best}**({methods[best]})다. 10게임 중 R5의 {int(val(best,'유지 수 평균'))}게임을 유지했다. 1106~1255회의 기존 대비 5등 이상 당첨 회차율 차이는 {val(best,'자체 %')-val(refid,'자체 %'):+.2f}%p, 4등 이상은 {int(val(best,'4등 이상')-val(refid,'4등 이상')):+d}게임이다.\n")
    post('실험실1은 10번 원본과 95998번 압축, 실험실3은 2162번으로 고정했다. R5 원본 12,000개에서 고른 최종 10게임만 평가했다. 5등 이상이 한 게임이라도 맞으면 당첨 회차 1회다. 등수별로는 해당하는 모든 게임을 센다. 동일한 100개 시드의 반복은 회차 안에서 먼저 평균한다. 각 기간은 1255회까지다.\n')
    post('## 기존과 선정 후보의 최종 10게임\n')
    table(lines,['기간','방식','5등 이상 회차율','4등 이상 회차율',*grades,'4등 이상','3등 이상'],[[f'{w}회',k,pct(val(k,'자체 %',w)),pct(val(k,'4등 이상 %',w)),*[row(k,w)[g] for g in grades+['4등 이상','3등 이상']]] for w in periods for k in (refid,best)])
    post('### 기존에 당첨된 게임의 유지 여부 · 최근 150회\n')
    keep=[x for x in get('등수별유지') if x['설정']==best]
    table(lines,['등수','기존','유지','탈락','추가','최종'],[[x['등수']+'등',*[x[g] for g in ['기존','유지','탈락','신규','최종']]] for x in keep])
    post('## 14개 방향별 결과\n')
    post('각 행은 해당 방향에서 805~954회 재비교로 고정한 설정이다. 아래 표로 대표를 다시 선정하지 않았다. 마지막 세 열의 등수 집계는 최근 150회 15만 게임 기준이다.\n')
    table(lines,['설정','방향','유지','최근 50회','100회','150회','4등 이상','3등 이상','2등 이상'],[[k,methods[k],int(val(k,'유지 수 평균')),*[pct(val(k,'자체 %',w)) for w in periods],row(k)['4등 이상'],row(k)['3등 이상'],int(val(k,'2등')+val(k,'1등'))] for k in keys])
    post('### 단독·합산과 등수별 개수 · 최근 150회\n')
    post('단독은 실험실1과 3이 모두 실패하고 실험실2만 당첨된 회차를 시드별로 센 뒤 평균했다. 합산은 세 방식의 30게임 중 하나 이상 당첨된 비율이다.\n')
    table(lines,['설정','단독 평균','합산',*grades],[[k,row(k)['단독 평균'],pct(val(k,'합산 %')),*[row(k)[q] for q in grades]] for k in keys])
    post('### 1·2등 출처 · 기본 100개 시드\n')
    top={}
    for r in get('상위당첨'):
        if 2101<=int(r['시드'])<=2200 and int(r['등수'])<=2:
            ident=(r['시드'],r['회차'],r['등수'],r['출처'])
            top.setdefault(ident,[]).append(r['설정'])
    table(lines,['시드','회차','등수','출처','해당 설정'],[[*k,', '.join(v)] for k,v in top.items()])
    post('같은 게임이 여러 설정에서 유지됐을 수 있으므로 설정별 당첨 건수를 서로 합산하면 안 된다.\n')
    post('## 50회씩 나눈 세 구간과 시드 변경\n')
    blocks=get('구간별')
    table(lines,['설정','1106~1155회','1156~1205회','1206~1255회','기본 100개','추가 10개','새 32개'],[[k,*[pct(x['자체 %']) for x in blocks if x['설정']==k],*[pct(val(k,'자체 %',150,g)) for g in ['기본 100개','보조 10개','새 32개']]] for k in keys])
    post('새 32개 시드는 실험실2만 61001~61032로 다시 생성했다. 실험실1·3은 기존 2101~2132 시드의 번호를 유지했다. 같은 150회에 대한 반복 비교라 독립적인 새 추첨은 아니다.\n')
    post('## 기존과의 차이와 불확실성\n')
    post('회차별로 짝지은 차이의 정규근사 95% 구간, Bonferroni 보정(14개 방향 × 3지표 × 3기간), 5회 단위 재표집을 표시했다. 이전 실험에 여러 번 사용한 추첨이므로 과거 선택 편향이 남는다.\n')
    ranges=[r for r in get('회차차이') if r['설정']==best]
    table(lines,['기간','지표','차이 %p','95% 구간','보정 구간','5회 재표집 구간'],[[x['기간'],x['지표'],f"{float(x['차이 %p']):+.2f}",*[f"{float(x[t+' 하한']):+.2f} ~ {float(x[t+' 상한']):+.2f}" for t in ['95%','126개 보정','5회 재표집']]] for x in ranges])
    post('## 균등 추첨을 가정한 계산\n')
    post('각 회차에서 8,145,060가지 본번호 중 한 게임이라도 적중하는 비율을 구해 평균했다. 실험실2 안에서 두 게임은 번호를 최대 한 개만 공유하므로 동시에 4등 이상에 들 수 없다. 4등 이상은 10×11,350/8,145,060, 3등 이상은 10×235/8,145,060, 1등은 10/8,145,060으로 모든 방식이 같다. 시뮬레이션에서의 상위 적중 차이가 앞으로의 당첨 확률 변화라는 뜻은 아니다.\n')
    table(lines,['설정','자체 5등 이상','합산 5등 이상','합산 4등 이상'],[[k,*[f'{val(k,g):.5f}%' for g in ['자체 계산 %','합산 계산 %','합산 계산 4등 이상 %']]] for k in keys])
    post('## 선정과 점검 기록\n')
    post('655~804회에서 탐색하고 805~954회에서 재비교한 뒤 955~1104회에서 각 방향의 대표 14개를 기존과 비교했다. 두 당첨 회차율이 기존 이상인 후보를 우선하고 사전 점수로 한 후보를 확정했다. 1105회는 채점에서 제외했다. 최근 구간 성적은 확정한 뒤 확인했다.\n')
    table(lines,['시각','방향','보완','탐색','재비교','누적 우수','점수 차이','다음 구간'],[[x['시각'],x['방향'],x['추가 조정'],x['탐색 수'],x['재비교 수'],x['누적 우수'],f"{float(x['개선 폭']):+.3f}",x['다음 단계']] for x in steps])
    post('### 후보를 고른 구간 · 955~1104회\n')
    table(lines,['설정','자체','4등 이상','두 기준 충족','점수'],[[k,pct(v['rate']),pct(v['high']),'예' if v['passes'] else '아니요',f"{v['score']:.3f}"] for k,v in final['review'].items()])
    post(f"방식마다 153개 묶음을 전수 열거로 대조했다. 상위 적중과 구간 경계 등을 포함한 {audit['checks']:,}게임을 별도의 집합 연산으로 다시 채점했다. 기기와 앱에는 변경을 적용하지 않았다. 설정과 입력은 실험계획.md 및 records/locked.json, records/leaders.json에 기록했다.\n")
    with open(out/'결과.md','x') as f:f.write('\n'.join(lines))
    save(out/'종료기록.json',dict(at=clock(time.time()),scanned=scanned,reviewed=reviewed,best=best,files={str(p):digest(p) for p in Path('.').rglob('*') if p.is_file() and not p.name.endswith('.part')}))
    print(scanned,reviewed,best,clock(time.time()))
if __name__=='__main__':report()
