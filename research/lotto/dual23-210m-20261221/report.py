from grade import *
def table(data,title,rows):
    data.append('| '+' | '.join(title)+' |')
    data.append('|'+'---|'*len(title))
    for row in rows:
        assert len(title)==len(row)
        data.append('| '+' | '.join(map(str,row))+' |')
    data.append('')
def dataset(file):
    with open(out/file,encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def report():
    audit=read(out/'집계.json')
    for p,h in audit['files'].items():assert digest(p)==h,p
    checks=dataset('30분점검.csv')
    samples=dataset('실험실별.csv');packs=dataset('세방식합산.csv')
    high=dataset('상위등수.csv');comparison=dataset('회차차이.csv')
    plan=read('records/plan.json')
    data=[];post=data.append
    pct=lambda x:f'{float(x):.2f}%'
    def find(rows,n,d,w):return next(x for x in rows if x[:3]==[n,d,str(w)])
    cond=['현행','2만 변경','3만 변경','둘 다 변경'];default='기본 100개'
    names=[label(k) for k in (1,2,20,3,30)]
    post('# 실험실 2·3 동시 탐색 결과\n')
    post(f"한국 시각 {plan['kst'][0][:19].replace('T',' ')} ~ {plan['kst'][1][:19].replace('T',' ')}. 각각 210분, 30분 간격 7회 점검.\n")
    for k in (2,3):
        rows=[x for x in checks if x[0]==str(k)];s=read(slot(k,7))['best']['spec']
        msg=f'R5의 기존 {s[1]}게임을 유지하고 {10-s[1]}게임을 R5 원본 12,000개에서 다시 골랐다.' if k==2 else '45개 번호를 모두 사용해 10게임을 직접 만들었다.'
        post(f"- **{label(k*10)}** · {sum(int(x[4]) for x in rows):,}개 설정, {sum(int(x[6]) for x in rows):,}개 재비교. {msg}")
    post('\n실험실 1은 10번 원본과 95998번 압축을 사용했다. 실험실 2는 R5-F52-6A, 실험실 3은 2162번 6+4가 기존 기준이다. 최종 10게임 중 5등 이상이 하나라도 있으면 회차를 한 번만 세고, 등수별 집계에서는 당첨된 게임을 모두 센다. 12,000개 원본은 채점하지 않는다.\n')
    post('## 기본 시드 100개로 본 실험실별 결과\n')
    for w in periods:
        post(f'### {1256-w}~1255회 · 최근 {w}회 · 방식별 {1000*w:,}게임\n')
        rows=[find(samples,n,default,w) for n in names]
        table(data,['실험실','5등 이상 회차율','4등 이상 회차율',*grades,'4등 이상 게임'],[[x[0],pct(x[7]),pct(x[8]),*x[9:15]] for x in rows])
    post('## 30게임 합산과 단독 당첨\n')
    post('세 방식 중 하나라도 당첨되면 합산 당첨이다. 단독은 다른 두 실험실이 모두 실패한 회차 중 해당 실험실만 당첨된 횟수의 시드당 평균이다.\n')
    for w in periods:
        rows=[find(packs,n,default,w) for n in cond]
        post(f'### 최근 {w}회\n')
        table(data,['구성','합산','2 단독','3 단독',*grades,'4등 이상 회차율'],[[x[0],pct(x[5]),x[6],x[7],*x[8:13],pct(x[13])] for x in rows])
    post('## 구간별 변화와 반복 확인\n')
    sub=dataset('구간별.csv')
    table(data,['유형','1106~1155회','1156~1205회','1206~1255회','최고·최저 차이'],[[n,*[pct(y) for y in v],f'{max(v)-min(v):.2f}%p'] for n in names for v in [[float(row[3]) for row in sub if row[0]==n]]])
    for title,src,groups,col in [('자체',samples,names,7),('합산',packs,cond,5)]:
        post('### '+title+' 당첨률\n')
        table(data,['유형','150회 기본 100개','추가 10개','단일 2101','955~1104회 16개'],[[n,*[pct(find(src,n,d,150)[col]) for d in [default,'보조 10개','단일 2101','이전 16개']]] for n in groups])
    post('## 최근 150회 1·2등 내역\n')
    top=[x for x in high if 2101<=int(x[1])<=2200 and int(x[4])<=2 and x[0]!=label(23)]
    if top:table(data,['방식','시드','회차','게임','등수','기존 게임 여부'],top)
    else:post('기본 시드 100개에서 실험실 2·3의 1·2등은 없었다.\n')
    post('## 같은 추첨 회차에서 기존 대비 차이\n')
    post('각 방식의 시드별 결과를 회차 안에서 먼저 평균했다. 정규근사 95% 구간, 지표 7개와 기간 3개를 고려한 Bonferroni 구간과 5회씩 재표집한 구간이다. 이전 연구에서 같은 회차를 사용한 선택 편향까지 제거할 수 없다.\n')
    table(data,['방식','지표','차이 %p','95% 구간','보정 구간','5회 재표집 구간'],[[x[0],x[1],f'{float(x[3]):+.2f}',*[f'{float(x[j]):+.2f} ~ {float(x[j+1]):+.2f}' for j in (4,6,8)]] for x in comparison if x[2]=='150'])
    post('## 모든 본번호 조합이 동일 확률일 때\n')
    post('조합별로 8,145,060가지 본번호 중 당첨을 포함하는 경우의 비율을 구해 평균했다. 개별 실험실 2·3에서 두 게임이 같은 번호를 둘 이상 공유하지 않으면 4등 이상인 추첨은 두 게임에 동시에 생길 수 없다. 이 경우 10게임의 계산 확률은 전부 같다.\n')
    rows=[find(packs,n,default,150) for n in cond]
    table(data,['구성','합산 5등 이상 계산 확률','합산 4등 이상 계산 확률'],[[x[0],f'{float(x[14]):.5f}%',f'{float(x[15]):.5f}%'] for x in rows])
    post('## 30분 점검\n')
    table(data,['실험실','점검','시각','방향','설정','재비교','점수 변화','다음 단계'],[[x[0],x[1],x[2],x[3],x[4],x[6],f'{float(x[9]):+.3f}',x[10]] for x in checks])
    post('점수 구성은 실험계획.md에 기록했다. 655~804회는 탐색용, 805~954회는 재비교용으로 썼다. 두 방식을 고정한 뒤 955~1104회와 1106~1255회를 채점했다. 각 반복은 같은 추첨에 대한 다른 생성이며 추가 추첨이 아니다. 과거에 사용한 회차의 결과로 다음 회차의 성적을 보장할 수 없다.\n')
    flags=[x['summary'][2] for x in read('records/boards.json')['boards']]
    post(f"18,900묶음 중 2번과 3번의 기존안 복귀는 각각 {flags[0]}회, 동시 변경 때 동일한 게임이 겹쳐 3번을 다시 구성한 경우는 {flags[2]}회였다. 조합별 152묶음씩 전수 열거 결과와 대조했다. 등수는 상위 게임 및 구간 경계 등을 포함한 {audit['checked']:,}게임을 별도 계산으로 확인했다. 기존 집계와 비교했으며 앱에는 변경을 적용하지 않았다.\n")
    outputfile=out/'결과.md'
    with outputfile.open('x') as f:f.write('\n'.join(data))
    save(out/'종료기록.json',dict(at=clock(time.time()),files={str(f):digest(f) for f in Path('.').rglob('*') if f.is_file() and not f.name.endswith('.part')}))
if __name__=='__main__':report()
