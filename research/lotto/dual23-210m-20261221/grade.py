from study import *
import math,csv
import numpy as np
from statistics import NormalDist
out=Path('results')
ff=np.dtype([('t','<i4'),('p','<i4'),('seed','<u8'),('one','<u8',10),('three','<u8',10),('old','<u8',10),('fixed','<i4'),('own','<i4'),('union','<i4'),('upper','<i4')])
result=np.dtype([('g','<u8',10),('own','<i4'),('union','<i4'),('upper','<i4'),('high','<i4'),('flag','<i4'),('pad','<i4')])
assert ff.itemsize==272 and result.itemsize==104

periods=[50,100,150]
panel=list(range(2001,2017))+list(range(2101,2201))+list(range(3001,3011))
sections=[('기본 100개',slice(16,116),1255),('단일 2101',slice(16,17),1255),('보조 10개',slice(116,None),1255),('이전 16개',slice(16),1104)]
main=sections[0][1]
grades=['5등','4등','3등','2등','1등']
draws=np.loadtxt('draws.tsv',dtype='<i4')
assert draws.shape==(1255,8) and (draws[:,0]==np.arange(1,1256)).all()
assert draws[:,1:].min()>=1 and draws[:,1:].max()<=45 and all(len(set(row))==7 for row in draws[:,1:])
def output(name,fields,rows):
    path=out/name
    if path.exists():
        with path.open(encoding='utf-8-sig') as f:assert list(csv.reader(f))==[fields]+[list(map(str,z)) for z in rows],name
        return
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fields)
        for r in rows:
            assert len(r)==len(fields),(name,len(r),len(fields))
            w.writerow(r)
def rank(g,t):
    b=np.uint64(1)<<(draws[t-1:t+149,1:].astype('u8')-1)
    win=b[:,:6].sum(1,dtype='u8')
    m=np.bitwise_count(g&win[None,:,None])
    r=np.maximum(m.astype('i2')-2,0)
    r+=(m==6)|((m==5)&((g&b[None,:,6,None])>0))
    assert ((m>=3)==(r>0)).all() and r.max()<=5
    return r
def verify(g,r,t):
    mask=r.max(2)>=3;mask[0]=True;mask[:,[0,49,50,99,100,149]]=True
    for p,j in np.argwhere(mask):
        goal=set(draws[t-1+j,1:7]);bonus=draws[t-1+j,7]
        for i,v in enumerate(g[p,j]):
            u=int(v);balls=set()
            while u:balls.add((u&-u).bit_length());u&=u-1
            m=len(balls&goal)
            score=5 if m==6 else 4 if m==5 and bonus in balls else max(m-2,0)
            assert len(balls)==6 and r[p,j,i]==score
    return int(mask.sum())*g.shape[2]
def gradeset(g):
    r=np.concatenate([rank(g[:16],955),rank(g[16:],1106)])
    n=verify(g[:16],r[:16],955)+verify(g[16:],r[16:],1106)
    return r,n
def prizes(r):return [int((r==j).sum()) for j in range(1,6)]


def files():
    plan=read('records/plan.json');record=read('records/final.json')
    assert time.time()>=plan['end']
    for group in [plan['files'],record['history'],read('base/pinned.json'),read('base/review.json')]:
        for path,h in group.items():assert digest(path)==h,path
    s=read('records/boards.json')
    assert s['config']==digest('records/final.json')
    boards={}
    for v in s['boards']:
        k=v['k'];assert v['spec']==record['config'][str(3 if k==23 else k)]
        assert digest(v['file'])==v['digest']
        x=np.fromfile(v['file'],result).reshape(126,150)
        assert x['flag'].sum()==v['summary'][2]
        assert np.all(x['own']<=1875065) and np.all(x['union']>x['own']) and np.all(x['upper']<=340500) and np.all(x['high']<=7050)
        boards[k]=x
    a=np.fromfile('data/set2.bin',ff).reshape(126,150)
    assert np.all(a['p']==np.array(panel)[:,None]) and np.all(a['t']==np.where(a['p']<2101,955,1106)+np.arange(150))
    assert np.array_equal(a['seed'],(0x4449524543543235+a['p'].astype('u8')*0x1D2BA63)^(a['t'].astype('u8')*1000003))
    assert np.all((boards[2]['g'][:,:,:,None]==a['old'][:,:,None,:]).any(3).sum(2)==record['config']['2'][1])
    assert np.all(np.any(boards[23]['g']!=boards[3]['g'],axis=2)==boards[23]['flag'])
    return a,boards
def review():
    steps=[]
    for k in (2,3):
        old=read(f'records/lab{k}-ref.json')
        for i in range(1,8):
            row=read(slot(k,i));b=row['best'];w=row['wave']
            for name,key in [('screen','scan'),('check','review')]:
                path=f'records/lab{k}-{name}{i}.jsonl';assert digest(path)==row[key]
                assert sum(1 for _ in open(path))==row['n' if name=='screen' else 'checked']
            assert (w if i==1 else max(old,w,key=priority))==b
            assert abs(row['gain']-b['score']+old['score'])<1e-8
            assert row['improved']==(row['gain']>=(.05 if k==2 else .10))
            steps.append([k,i,row['at'][11:19],row['direction'],row['n'],row['unique'],row['checked'],w['score'],b['score'],row['gain'],'종료' if i==7 else '유지' if row['improved'] else '변경',sum(b['hit'])/9,sum(b['high'])/9,*b['grades'],rule(b['spec'])])
            old=b
    output('30분점검.csv',['실험실','차수','시각','방향','설정','구성 수','재비교','이번 최고점','최고점','차이','후속','재비교 5등 이상 %','재비교 4등 이상 %',*grades,'최고 설정'],steps)
    return steps
def intervalrows(rows,what,baseline,new,t):
    for w in periods:
        d=(new[main,-w:].mean(0)-baseline[main,-w:].mean(0))*100
        mean=d.mean();se=d.std(ddof=1)/math.sqrt(w)
        z=NormalDist();ci=z.inv_cdf(.975)*se;bon=z.inv_cdf(1-.025/21)*se
        rng=np.random.default_rng(2026122123+w)
        indices=((rng.integers(0,w,(10000,w//5,1))+np.arange(5))%w).reshape(10000,w)
        lo,hi=np.quantile(d[indices].mean(1),[.025,.975])
        rows.append([what,t,w,mean,mean-ci,mean+ci,mean-bon,mean+bon,lo,hi,(d.sum()-d.max())/(w-1),(d.sum()-d.min())/(w-1)])
def reference(rows):
    with open('base/고정실험실.csv',encoding='utf-8-sig') as f:
        fixed={(x[0],int(x[1])):x for x in list(csv.reader(f))[1:]}
    with open('base/기본비교.csv',encoding='utf-8-sig') as f:
        r5={int(x[2]):x for x in list(csv.reader(f))[1:] if x[0]=='R5-F52-6A'}
    for w in periods:
        for k in [1,3]:
            row=rows[k,w];prev=fixed['실험실 '+str(k),w]
            assert row[6]==int(prev[2]) and row[9:14]==list(map(int,prev[4:9]))
        row=rows[2,w];prev=r5[w]
        assert row[6]==int(prev[6]) and row[9:14]==list(map(int,prev[8:13]))
def label(k):
    names={1:'실험실1 고정',2:'실험실2 R5',3:'실험실3 2162',23:'동시 변경 시 실험실3'}
    if k in names:return names[k]
    info=read(slot(k//10,7))['best']
    return '실험실'+str(k//10)+' 신규 '+topic[k//10][info['spec'][0]]
def grade():
    a,b=files();steps=review()
    g={1:a['one'],2:a['old'],3:a['three'],20:b[2]['g'],30:b[3]['g'],23:b[23]['g']}
    r={};checks=0;individual=[];combined=[];upper=[];ci=[];rows={};eachday=[];oneoff=[];sub=[]
    for k,tickets in g.items():
        if k==23 and not b[23]['flag'].sum():r[k]=r[30];continue
        score,n=gradeset(tickets);checks+=n;r[k]=score
        if k==1:continue
        for p,j,i in np.argwhere(score>=3):
            parents=g[2 if k in [2,20] else 3]
            src='기존 유지' if tickets[p,j,i] in parents[p,j] else '신규'
            upper.append([label(k),panel[p],int(a['t'][p,j]),i+1,6-int(score[p,j,i]),src])
    for k in [1,2,20,3,30]:
        y=r[k];hit=y.max(2)>0;high=y.max(2)>=2
        for w in periods:
            for group,z,end in sections:
                ix=z,slice(-w,None)
                pp=prizes(y[ix]);n=int(hit[ix].sum())
                vals=[label(k),group,w,end-w+1,end,hit[ix].size,n,hit[ix].mean()*100,high[ix].mean()*100,*pp,sum(pp[1:]),sum(pp[2:])]
                individual.append(vals)
                if group=='기본 100개':rows[k,w]=vals
        for i in range(3):
            ix=main,slice(i*50,50*(i+1))
            sub.append([label(k),1106+50*i,1155+50*i,hit[ix].mean()*100,high[ix].mean()*100,*prizes(y[ix])])
        if k in [20,30]:
            intervalrows(ci,label(k),r[k//10].max(2)>0,hit,'5등 이상')
            intervalrows(ci,label(k),r[k//10].max(2)>=2,high,'4등 이상')
    reference(rows)
    total0=None
    for groupname,x,y,idx in [('현행',2,3,0),('2만 변경',20,3,2),('3만 변경',2,30,3),('둘 다 변경',20,23,23)]:
        batch=np.concatenate([g[1],g[x],g[y]],2)
        assert batch.max()<1<<45 and np.all(np.bitwise_count(batch)==6) and (np.diff(np.sort(batch,axis=2),axis=2)>0).all()
        full=np.concatenate([r[1],r[x],r[y]],2)
        ha,hb,hc=[r[k].max(2)>0 for k in [1,x,y]]
        union=ha|hb|hc;solo2=hb&~ha&~hc;solo3=hc&~ha&~hb
        assert np.array_equal(union,full.max(2)>0)
        assert np.array_equal(solo2.astype(int)+(ha|hc),union.astype(int))
        assert np.array_equal(solo3.astype(int)+(ha|hb),union.astype(int))
        source=b[idx] if idx else a
        if total0 is None:total0=union
        else:intervalrows(ci,groupname,total0,union,'합산 5등 이상')
        for w in periods:
            for phase,z,end in sections:
                ix=z,slice(-w,None)
                n=union[ix].shape[0]
                combined.append([groupname,phase,w,union[ix].size,union[ix].sum(),union[ix].mean()*100,solo2[ix].sum()/n,solo3[ix].sum()/n,*prizes(full[ix]),(full[ix].max(2)>=2).mean()*100,source['union'][ix].mean()*100/N,source['upper'][ix].mean()*100/N,int((union[ix]&~total0[ix]).sum()),int((total0[ix]&~union[ix]).sum())])
        for j in range(150):
            ix=main,j
            eachday.append([groupname,j+1106,ha[ix].sum(),hb[ix].sum(),hc[ix].sum(),solo2[ix].sum(),solo3[ix].sum(),union[ix].sum(),*prizes(full[ix])])
            if solo2[16,j] or solo3[16,j]:oneoff.append([groupname,2101,j+1106,2 if solo2[16,j] else 3])
    output('실험실별.csv',['유형','반복','기간','처음','마지막','묶음','당첨 묶음','당첨률 %','4등 이상 회차율 %',*grades,'4등 이상 개수','3등 이상 개수'],individual)
    output('세방식합산.csv',['구성','반복','기간','묶음','당첨 묶음','합산 %','2 단독 회차 평균','3 단독 회차 평균',*grades,'4등 이상 회차율 %','계산 합산 %','계산 합산 4등 이상 %','현행보다 추가','현행 대비 소실'],combined)
    output('구간별.csv',['유형','처음','마지막','당첨률 %','4등 이상 회차율 %',*grades],sub)
    output('회차차이.csv',['후보','지표','기간','차이 %p','95% 하한','95% 상한','21개 보정 하한','21개 보정 상한','5회 재표집 하한','5회 재표집 상한','한 회차 제외 최소','한 회차 제외 최대'],ci)
    output('상위등수.csv',['유형','시드','회차','게임','등수','출처'],upper)
    output('회차별.csv',['구성','회차','실험실1','실험실2','실험실3','2 단독','3 단독','합산',*grades],eachday)
    output('단일시드단독회차.csv',['구성','시드','회차','실험실'],oneoff)
    save(out/'집계.json',dict(at=clock(time.time()),checked=checks,files={str(f):digest(f) for f in out.glob('*.csv')}))
    for k in (1,2,20,3,30):print(label(k),*[round(rows[k,w][7],2) for w in periods],rows[k,150][9:])
    for z in combined:
        if z[1]=='기본 100개' and z[2]==150:print(z[0],z[4:15])
    print('3등 이상',[(u[0],u[1:]) for u in upper if u[4]<=2 and 2101<=u[1]<=2200])
if __name__=='__main__':grade()
