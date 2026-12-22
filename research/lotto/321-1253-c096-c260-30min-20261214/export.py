from supplement import *
import csv
def method(k):
    alt={'C096':'가상 추첨 512개에 대한 기존 방식','C260':'적중 범위 확대 기준','B032':'기존 겹침 최소화','현행 균형형':'앱의 상위 260개 방식','앱 자동':'앱 균등 무작위','후보 무작위':'B032 260개 안에서 10개 무작위',
        'X1':'M128에서 두 장 교체 검토','X2':'X1에서 세 장 교체 검토','X3':'X2에서 네 장 교체 검토',
        'X4':'M128 이상에서 가상 적중 우선','X5':'C260 이상에서 가상 적중 우선',
        'Y1':'희소 번호부터 배치, 번호당 최대 2회 사용을 탐색해 X3과 비교','Y2':'희소 번호 탐색에서 가상 적중 우선',
        'Z1':'번호당 최대 3회 사용을 탐색해 Y1과 비교','Z2':'심화 탐색에서 가상 적중 우선'}
    if k in alt:return alt[k]
    i=int(k[1:])-1
    f,v=divmod(i,16)
    m,j=divmod(v,4)
    w=[100,300,720,1500][j]
    mc=['원래 가상 추첨','독립 가상 추첨','순위 구간 균등','후보와 균등 혼합']
    if f==0:return f'{mc[m]}, 가상 적중 가중치 {w}'
    if f==1:return ('C096 앞 순서' if v<8 else 'C096 중복 축소 순서')+f' {1+v%8}장 고정 후 나머지 교체'
    if f==2:return f'두 묶음 합집합과 가상 적중 상위 {[0,20,60,120][m]}개, 가중치 {w}'
    if f==3:return f'C260에서 가중치 {[100,250,600,1200][m]}, 최대 {[1,2,4,8][j]}번 교체'
    if f==4:return ['희소 1~3개','4~8개','9~20개','21개 이상'][m]+f' 적중 가상 추첨, 가중치 {[400,1000,2000,3500][j]}'
    if f==5:return 'C096 첫 장 유지, '+['번호 재사용 억제','번호 재사용 강한 억제','쌍별 두 번호 중복 억제','공통 번호 수 제곱 비용'][m]+f', 가중치 {w}'
    if f==6:return f'여러 장 재선발 {[112,144,168,192][m]}단계, {mc[j]}'
    desc=['원래 가상 추첨','독립 추첨도 합산','약한 분포 보강','원래 추첨 두 배 및 세 분포 합산'][j]
    return f'C260 이상, 최대 증가분의 {[0,50,90,100][m]}% 유지, {desc}'+(' 후 단일 교체' if i==127 else '')
def grab(tag):
    info=read(tag+'.json');a=read(tag+'-aux.json')
    info['methods'].update(a['methods'])
    return info
def generate():
    full,old,new=map(grab,['all64','old32','new32'])
    ids=LABELS+['Y1','Y2','Z1','Z2']
    ranking=['M%03d'%i for i in full['rank']]
    fairlist=sorted(ranking,key=lambda k:-full['methods'][k]['fairPct'])
    fields=['코드','방법','128개 중 과거 순위','128개 중 공정 추첨 순위','기존 8096 적중','신규 8096 적중','전체 16192 적중','실제 적중률','후보가 맞을 때 압축 성공률','5등','4등','3등','2등','1등','당첨 장수','첫 다섯 장 적중','뒤 다섯 장에서만 적중','평균 고유 번호 수','공정 추첨 시 적중 확률','C260 대비 변화 %p','C260보다 범위 넓음','범위 같음','범위 좁음','선정용 가상 추첨 적중률','점검용 가상 추첨 적중률']
    with (HERE/'결합_방식별_성적.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        for k in ['현행 균형형','B032','C096','C260','앱 자동','후보 무작위']+ranking+ids[129:134]+ids[139:]:
            v=full['methods'][k];a=old['methods'][k];b=new['methods'][k]
            assert v['hits']==a['hits']+b['hits']==v['first']+v['second']
            assert sum(v['grade5to1'])==v['winningTickets'] and np.array_equal(v['grade5to1'],np.add(a['grade5to1'],b['grade5to1']))
            assert abs(v['fairPct']-(a['fairPct']+b['fairPct'])/2)<1e-7
            sim=v.get('simPct')
            row=[k,method(k),ranking.index(k)+1 if k in ranking else '',fairlist.index(k)+1 if k in fairlist else '',a['hits'],b['hits'],v['hits'],f"{v['pct']:.3f}%",'' if v['cond'] is None else f"{v['cond']:.3f}%",*v['grade5to1'],v['winningTickets'],v['first'],v['second'],round(v['unique'],3),f"{v['fairPct']:.5f}%",round(v['vsC260pp'],6),*v['fairWTL'],f"{sim[0]:.3f}%" if sim else '',f"{sim[3]:.3f}%" if sim else '']
            assert len(row)==len(fields)
            writer.writerow(row)
    with (HERE/'결합_방식별_성적.csv').open(encoding='utf-8-sig') as fp:
        saved=list(csv.reader(fp))
        assert len(saved)==144 and len(set(r[0] for r in saved))==144
    robust=[k for k in ids if full['methods'][k]['fairWTL'][2]==0 and k!='C260']
    higher=[k for k in robust if all(g['methods'][k]['hits']>max(g['methods'][b]['hits'] for b in ['C260','C096','현행 균형형']) for g in [old,new])]
    print('exported',len(ids),'cases. Selected names',[(k,method(k)) for k in {old['leader'],new['leader'],full['leader']}])
    print('both',higher,'top fair',fairlist[:4])
    jsonwrite('checks.json',dict(rows=len(ids),noLoss=robust,aheadAll=higher,topFair=fairlist[:4],temporal=early,oldLead=leader))
if __name__=='__main__':generate()
