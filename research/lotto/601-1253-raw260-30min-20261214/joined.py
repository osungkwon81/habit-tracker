from extcalc import *
from report import saveCsv
from collections import defaultdict
def readCsv(name):
    with (HERE/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def table():
    allrows=[]
    def insert(section,title,placement,raw,subset,hits,counts,cover):
        h=int(hits);n=6072;ct=list(map(int,counts))
        assert h<=sum(ct)<=10*h
        avg=lambda x:round(float(x),6) if x!='' else ''
        allrows.append([section,title,placement,avg(raw),avg(subset),h,round(h*100/n,6),*ct,round(sum(ct)*10/n,6),avg(cover),h-1501])
    for row in readCsv('구간별비교'):
        if row[0]!='전체':continue
        title=row[1]
        if title.startswith('R') and title.endswith(' + M021'):continue
        insert('기준 및 대조',title,'별도 비교',row[3],row[4],row[5],row[7:12],row[13])
    for row in readCsv('조합128개'):
        insert('기본 128',row[0]+' + M021','구간 선발' if row[13]=='1' else '탐색',row[1],row[2],row[4],row[6:11],row[14])
    for row in readCsv('확장전체성적'):
        if row[0]=='전체' and row[2]!='대조':
            insert('추가 80',row[1],row[2],row[4],row[5],row[6],row[8:13],row[14])
    for row in readCsv('원본고정비교'):
        if row[0]=='1001~1253' and row[2]!='대조':
            insert('원본 유지 16',row[1],row[2],row[7],row[8],row[9],row[11:16],row[16])
    assert len(allrows)==231 and len(set(v[1] for v in allrows))==231
    cols=['종류','이름','구분','원본 평균','260개 평균','적중 묶음 수','당첨률%','5등','4등','3등','2등','1등','게임당 적중률%','공정추첨 적중 범위%','현행 대비 묶음 수']
    ordered=allrows[:7]+sorted(allrows[7:],key=lambda v:(-v[5],v[1]))
    saveCsv('통합비교',[cols,*ordered])
    print('counts',len(allrows),sum(v[10] for v in allrows[7:]),sum(v[11] for v in allrows[7:]))
    print('leaders',[(v[1],v[5],v[6]) for v in ordered[7:13]])
    print('max total',max(allrows[7:],key=lambda v:sum(v[7:12])))
    return {v[1]:v for v in allrows[7:]}
def verify_rare(est):
    cols=['설정','시드','회차','등수','최종게임순서']
    detail=[]
    rawrecords=defaultdict(lambda:np.zeros((3,5),dtype=np.int64))
    def inspect(p,name,ix,raw,stage,games,grades):
        for j,place in zip(*np.where((grades==1)|(grades==2))):
            panel=p+j//253;r=j%253+1001
            nums={z+1 for z in range(45) if int(games[j,place])>>z&1}
            draw=set(DRAWS[r-1,1:7])
            rank=1 if draw==nums else 2 if len(nums&draw)==5 and DRAWS[r-1,7] in nums else 0
            assert int(grades[j,place])==rank
            detail.append([name,int(panel),int(r),rank,int(place+1)])
        counted=num(grades)
        assert np.all(counted<=stage) and np.all(stage<=raw)
        rawrecords[name]+=np.stack((raw.sum(0),stage.sum(0),counted.sum(0))).astype('i8')
    for p in P:
        tag='x'+str(p)
        with np.load(HERE/f'panel{p}.npz') as v:
            raw,stage,g,labels=v['raw'],v['stage'],v['games'],v['grades']
            for j,k in enumerate(ALL):
                inspect(p,name(k)+' + M021',j,raw[:,k//10],stage[:,j],g[:,j,1],labels[:,j,1])
        with np.load(HERE/(tag+'-pools.npz')) as v:
            raw,stage=v['raw'],v['stage']
        for suffix in ['-results','-extra']:
            with np.load(HERE/(tag+suffix+'.npz')) as z:
                g,labels=z['games'],z['grades']
                for j,k in enumerate(z['cases']):
                    for m in range(3 if k%4>=2 else 2):
                        inspect(p,namex(k,m),j,raw[:,k//4],stage[:,k],g[:,j,m],labels[:,j,m])
        with np.load(HERE/f'h{tag}-inputs.npz') as inp,np.load(HERE/f'h{tag}-out.npz') as z:
            g,labels=z['games'],z['grades'];s=inp['stage']
            for j,h in enumerate([5,20,35,50,65,80,90,100]):
                for m in range(2):
                    inspect(p,f'H{h:02d} + '+LABELS[m],j,raw[:,0],s[:,j],g[:,j,m],labels[:,j,m])
    assert set(est)==set(rawrecords)
    stages=[['이름','단계','5등','4등','3등','2등','1등']]
    for k in est:
        x=rawrecords[k]
        assert np.array_equal(x[2],est[k][7:12])
        assert abs(x[0].sum()/6072-est[k][3])<1e-5 and abs(x[1].sum()/6072-est[k][4])<1e-5
        for j,st in enumerate(['원본','후보','최종']):stages.append([k,st,*x[j]])
    saveCsv('224개단계별당첨',stages)
    saveCsv('상위등수검산',[cols,*detail])
    print('confirmed',len(est),'high grades',detail)
if __name__=='__main__':verify_rare(table())
