from grade import *
def get(name):
    with open(out/(name+'.csv'),encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def table(lines,heads,rows):
    lines.append('| '+' | '.join(heads)+' |')
    lines.append('|'+'---|'*len(heads))
    for r in rows:
        assert len(r)==len(heads)
        lines.append('| '+' | '.join(map(str,r))+' |')
    lines.append('')
def pct(x):return f'{float(x):.2f}%'
def report():
    audit=read(out/'집계.json')
    for path,h in audit['files'].items():assert digest(path)==h
    plan=read('records/plan.json');final=read('records/final.json');best=final['best']
    steps=get('점검');scanned=sum(int(x['탐색 수']) for x in steps);reviewed=sum(int(x['재비교 수']) for x in steps)
    directions=['점수 조정','6~9게임 유지','6+4 번호 맞교환','상황별 배치']
    keys=['2162']+[v['case'] for v in final['leaders'].values()]
    headings=dict(zip(keys,['현행']+directions))
    data={(r['설정'],int(r['기간']),r['시드']):r for r in get('보조비교')}
    def row(k,w=150,g='기본 100개'):return data[k,w,g]
    def val(k,c,w=150,g='기본 100개'):return float(row(k,w,g)[c])
    lines=[];say=lines.append
    say('# 실험실3 2162 집중 실험\n')
    say(f"한국 시각 {plan['kst'][0][:19].replace('T',' ')} ~ {plan['kst'][1][11:19]} · 후보 65,536개 사전 준비 · {scanned:,}개 탐색 · {reviewed:,}개 재비교\n")
    say(f"805~954회 재비교에서 선정한 대표는 **{best}({headings[best]})**다. 아래의 최근 회차 성적은 후보를 고정한 뒤 채점했다. 실험실1과 2의 게임은 동일하게 유지했다.\n")
    diff=val(best,'자체 %')-val('2162','자체 %');hi=int(val(best,'4등 이상')-val('2162','4등 이상'))
    say(f"1106~1255회에서 대표 후보의 당첨 회차율은 {pct(val(best,'자체 %'))}로 기존 대비 {diff:+.2f}%p, 4등 이상은 {int(val(best,'4등 이상'))}게임으로 {hi:+d}게임 차이다. 후보 선택에 쓰지 않은 과거 구간도 이전 실험에 사용됐으므로 미래 성적 검증과 구분한다.\n")
    say('## 실험실3 최종 10게임\n')
    say('회차·시드별로 10게임에 5등 이상이 하나라도 있으면 1회로 센다. 등수는 해당 등수를 맞힌 게임 수다. 각 회차의 100개 시드는 생성의 반복이다. 독립 추첨 수는 회차 수와 같다. 단독은 실험실1과 2가 모두 실패하고 3만 당첨된 시드당 평균 회차 수다. 합산은 세 실험실의 30게임 중 하나 이상이 당첨된 비율이다.\n')
    for w in periods[::-1]:
        say(f'### 최근 {w}회 · {1256-w}~1255회 · 방식당 {w*1000:,}게임\n')
        table(lines,['설정','방식','당첨률','단독','합산',*grades,'4등 이상'],[[k,headings[k],pct(val(k,'자체 %',w)),row(k,w)['단독 평균'],pct(val(k,'합산 %',w)),*[row(k,w)[c] for c in grades+['4등 이상']]] for k in keys])
    say('## 50회씩 나눈 결과\n')
    blocks=get('구간별')
    table(lines,['설정','1106~1155회','1156~1205회','1206~1255회','최고·최저 차이'],[[k,*[pct(v) for v in seq],f'{max(seq)-min(seq):.2f}%p'] for k in keys for seq in [[float(x['자체 %']) for x in blocks if x['설정']==k]]])
    say('## 생성 시드를 바꾼 결과\n')
    table(lines,['설정','기본 100개','추가 10개','단일 2101','955~1104회 16개'],[[k,*[pct(val(k,'자체 %',150,g)) for g in ['기본 100개','보조 10개','단일 2101','이전 16개']]] for k in keys])
    say('## 1·2등 내역\n')
    top=[[r[f] for f in ['설정','시드','회차','게임','등수','출처']] for r in get('상위당첨') if 2101<=int(r['시드'])<=2200 and int(r['등수'])<=2]
    if top:table(lines,['설정','시드','회차','게임','등수','출처'],top)
    else:say('최근 150회 기본 시드에서 기존 방식과 네 대표 후보 모두 1·2등이 없었다.\n')
    say('## 기존 대비 차이와 불확실성\n')
    say('같은 회차의 시드 평균을 짝지어 계산한 차이다. 4개 후보, 3개 지표, 3개 기간에 대한 Bonferroni 보정과 5회 단위 재표집을 함께 표시했다. 과거 반복 연구에 따른 선택 편향까지 제거한 수치는 아니다.\n')
    cirows=[r for r in get('회차차이') if r['기간']=='150']
    table(lines,['설정','지표','차이 %p','95% 구간','보정 구간','5회 재표집 구간'],[[x['설정'],x['지표'],f"{float(x['차이 %p']):+.2f}",*[f"{float(x[t+' 하한']):+.2f} ~ {float(x[t+' 상한']):+.2f}" for t in ['95%','36개 보정','5회 재표집']]] for x in cirows])
    say('## 균등 추첨 가정에 따른 계산\n')
    say('8,145,060가지 본번호 중 한 게임이라도 적중하는 범위의 비율을 회차와 시드별로 구해 평균했다. 실험실3의 모든 묶음에서 두 게임은 번호를 하나까지만 공유한다. 따라서 두 게임이 동시에 4등 이상이 될 수 없으며 10게임에서 4등 이상이 나올 계산 확률은 모든 후보가 동일하다. 1등은 서로 다른 10게임이면 10/8,145,060이다.\n')
    table(lines,['설정','평균 유지 수','자체 5등 이상','합산 5등 이상','합산 4등 이상'],[[k,f"{val(k,'유지 수 평균'):.2f}",*[f"{val(k,f):.5f}%" for f in ['자체 계산 %','합산 계산 %','합산 계산 4등 이상 %']]] for k in keys])
    say('## 30분 점검 기록\n')
    table(lines,['시각','방향','직전 후보 조정','탐색','재비교','누적 우수','점수 변화','후속'],[[x['시각'],x['방향'],x['추가 조정'],x['탐색 수'],x['재비교 수'],x['누적 우수'],f"{float(x['개선 폭']):+.3f}",x['다음 단계']] for x in steps])
    say('탐색은 655~804회, 재비교는 805~954회에서 했다. 설정을 확정한 뒤 955~1104회와 1106~1255회를 채점했다. 1105회는 평가에서 제외했다. 점수와 방향 전환 기준은 실험계획.md, 최종 설정은 records/final.json에 있다.\n')
    say(f"기존 2162와 실험실1·2 합산의 과거 집계를 대조했다. 방식별 152묶음은 전수 열거로 확인했고 상위 적중 및 구간 경계 등 {audit['checks']:,}게임은 별도 집합 연산으로 채점을 대조했다. 앱이나 휴대폰에는 변경을 적용하지 않았다.\n")
    with open(out/'결과.md','x') as f:f.write('\n'.join(lines))
    save(out/'종료기록.json',dict(at=clock(time.time()),scanned=scanned,reviewed=reviewed,best=best,files={str(p):digest(p) for p in Path('.').rglob('*') if p.is_file() and not p.name.endswith('.part')}))
    print(scanned,reviewed,best,clock(time.time()))
if __name__=='__main__':report()
