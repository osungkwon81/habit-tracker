from search import *
import math,csv
import numpy as np
from statistics import NormalDist
out=Path('results')
ff=np.dtype([('t','<i4'),('p','<i4'),('seed','<u8'),('one','<u8',10),('three','<u8',10),('old','<u8',10),('fixed','<i4'),('own','<i4'),('union','<i4'),('upper','<i4')])
result=np.dtype([('g','<u8',10),('own','<i4'),('union','<i4'),('solo','<i4'),('upper','<i4'),('high','<i4'),('fallback','<i4')])
assert ff.itemsize==272 and result.itemsize==104
keys=[-1,0]+tiers
periods=[50,100,150]
panel=list(range(2001,2017))+list(range(2101,2201))+list(range(3001,3011))
sections=[('기본 100개',slice(16,116),1255),('단일 2101',slice(16,17),1255),('보조 10개',slice(116,None),1255),('이전 16개',slice(16),1104)]
main=sections[0][1]
grades=['5등','4등','3등','2등','1등']
draws=np.loadtxt('base/draws.tsv',dtype='<i4')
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
def inputs():
    for p,h in read('base/frozen.json')['files'].items():assert digest(p)==h,p
    for file in ['search.sha256','grading.sha256']:
        for line in Path(file).read_text().splitlines():
            h,p=line.split(maxsplit=1);assert digest(p.strip())==h,p
    for i in range(1,7):
        v=read(slot(i))
        for name in ('scan','review'):
            assert digest(f'records/{name}{i}.jsonl')==v[name]
    a=np.fromfile('data/set2.bin',ff).reshape(126,150)
    assert np.all(a['p']==np.array(panel)[:,None])
    assert np.all(a['t']==np.where(a['p']<2101,955,1106)+np.arange(150))
    assert np.array_equal(a['seed'],(0x4449524543543235+a['p'].astype('u8')*0x1D2BA63)^(a['t'].astype('u8')*1000003))
    return a
def collect(a):
    lock=read('records/locked.json')
    assert digest(slot(6))==lock['last'] and digest('runner')==lock['program'] and digest('data/set2.bin')==lock['frames']
    boards={-1:np.fromfile('base/R5.bin',result).reshape(126,150),0:np.fromfile('base/C.bin',result).reshape(126,150)}
    for v in lock['files']:
        k=v['k'];s=v['spec']
        assert v['name']==ids[k] and tag(k,s)==Path(v['path']).stem
        assert s==read(slot(6))['choices'][str(k)]['best']['spec']
        assert digest(v['path'])==v['sha'] and digest(v['log'])==v['summary']
        x=np.fromfile(v['path'],result).reshape(126,150)
        vals=list(map(int,Path(v['log']).read_text().split()))
        assert vals[:2]==[152,18900] and vals[3]==x['fallback'].sum()
        assert vals[5:]==[x[q].sum() for q in ('own','union','upper','high')]+[a['union'].sum(),a['upper'].sum()]
        boards[k]=x
    assert list(boards)==keys
    for k,x in boards.items():
        assert np.all(x['own']<=1875065) and np.all(x['solo']>0) and np.all(x['own']>=x['solo'])
        assert np.all(x['union']-a['fixed']==x['solo']) and np.all(x['high']<=7050)
        g=np.concatenate([a['one'],a['three'],x['g']],axis=-1)
        assert g.max()<(1<<45) and np.all(np.bitwise_count(g)==6) and (np.diff(np.sort(g,axis=2),axis=2)>0).all()
        maxoverlap=np.zeros((126,150),dtype=int)
        for i in range(1,10):
            maxoverlap=np.maximum(maxoverlap,np.bitwise_count(x['g'][:,:,:i]&x['g'][:,:,i,None]).max(2))
        assert np.array_equal(maxoverlap>1,x['fallback'])
        if k==-1:
            assert np.array_equal(a['old'],x['g'])
            for q in ['own','union','upper']:assert np.array_equal(a[q],x[q])
        if k>0:
            assert (x['g'][:,:,:,None]==a['old'][:,:,None,:]).any(3).sum(2).min()==k%10
            assert (x['g'][:,:,:,None]==a['old'][:,:,None,:]).any(3).sum(2).max()==k%10
            if k<10:assert np.all((x['g'][:,:,:,None]==boards[0]['g'][:,:,None,:]).any(3).sum(2)==10-k)
            info=next(v for v in lock['files'] if v['k']==k)
            lost=((maxoverlap>=4)|(x['high']<boards[-1]['high'])).sum()
            assert lost==int(Path(info['log']).read_text().split()[4])
    return boards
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

def intervals(res):
    rows=[];rng=np.random.default_rng(2026122145);z=NormalDist()
    count=8*2*3*3
    for w in periods:
        idx=((rng.integers(0,w,(10000,w//5,1))+np.arange(5))%w).reshape(10000,w)
        for k in tiers:
            for ref in [-1,0]:
                for i,title in enumerate(['자체 당첨률','합산·단독 당첨률','자체 4등 이상 당첨률']):
                    d=(res[k][i][main,-w:].mean(0)-res[ref][i][main,-w:].mean(0))*100
                    diff=d.mean();se=d.std(ddof=1)/math.sqrt(w)
                    m=z.inv_cdf(.975)*se;u=z.inv_cdf(1-.025/count)*se
                    lo,hi=np.quantile(d[idx].mean(1),[.025,.975])
                    rows.append([ids[k],ids[ref],w,title,diff,diff-m,diff+m,diff-u,diff+u,lo,hi,(d.sum()-d.max())/(w-1),(d.sum()-d.min())/(w-1)])
    output('회차차이.csv',['후보','비교','기간','지표','차이 %p','95% 하한','95% 상한','144개 보정 하한','144개 보정 상한','5회 재표집 하한','5회 재표집 상한','한 회차 제외 최소','한 회차 제외 최대'],rows)
def where(boards,p,j,u):
    for k in [-1,0]:
        for i,t in enumerate(boards[k]['g'][p,j]):
            if t==u:return ids[k],i+1
    return 'C 재선발',''
def compare_old(rows):
    with open('base/기본비교.csv',encoding='utf-8-sig') as f:
        old={(r[0],int(r[2])):r for r in list(csv.reader(f))[1:]}
    for k in [-1,0]:
        for w in periods:
            assert [str(y) for y in rows[k,w]]==old[ids[k],w]
def judge():
    a=inputs();boards=collect(a)
    one,checks=gradeset(a['one']);third,more=gradeset(a['three']);checks+=more
    fixed=np.concatenate([one,third],axis=2);base=fixed.max(2)>0
    summary={};allrows=[];parts=[];dates=[];daily=[];high=[];res={};fixedrows=[]
    for w in periods:
        for name,r in [('실험실 1',one),('실험실 3',third),('고정 20게임',fixed)]:
            v=r[main,-w:];h=v.max(2)>0
            fixedrows.append([name,w,h.sum(),h.mean(),*prizes(v)])
    for k,x in boards.items():
        r,n=gradeset(x['g']);checks+=n
        total=np.concatenate([fixed,r],axis=-1)
        hit=r.max(2)>0;solo=hit&~base;union=hit|base
        assert np.array_equal(base.astype(int)+solo,union.astype(int))
        res[k]=(hit,union,r.max(2)>=2)
        for w in periods:
            for group,z,end in sections:
                scope=(z,slice(-w,None));v=r[scope]
                me=hit[scope];alone=solo[scope];u=union[scope];parent=base[scope]
                old=res[-1][1][scope]
                pp=prizes(v);agg=prizes(total[scope])
                assert int(u.sum())==int(parent.sum())+int(alone.sum())
                row=[ids[k],group,w,end-w+1,end,me.size,int(me.sum()),me.mean(),*pp,int(alone.sum()),alone.sum()/len(alone),alone.mean(),int(u.sum()),u.mean(),*[x[z0][scope].mean()/N for z0 in ('own','solo','union','upper','high')],sum(pp[1:]),sum(pp[2:]),int((u&~old).sum()),int((~u&old).sum()),int(x['fallback'][scope].sum()),*agg,int(parent.sum())]
                allrows.append(row)
                if group=='기본 100개':summary[k,w]=row
        for i in range(3):
            s=main,slice(50*i,50*(i+1))
            parts.append([ids[k],1106+i*50,1155+i*50,hit[s].mean(),solo[s].sum(),union[s].mean(),*prizes(r[s])])
        for t in range(150):
            s=(main,t)
            daily.append([ids[k],1106+t,hit[s].sum(),solo[s].sum(),union[s].sum(),*prizes(r[s]),x['union'][s].mean()/N])
            if solo[16,t]:dates.append([ids[k],2101,1106+t,*prizes(r[16,t])])
        for p,j,i in np.argwhere(r>=3):
            u=x['g'][p,j,i];src=where(boards,p,j,u)
            assert k>=10 or src[0]!='C 재선발'
            high.append([ids[k],panel[p],int(a['t'][p,j]),i+1,6-int(r[p,j,i]),int(solo[p,j]),*src])
    compare_old(summary)
    cols=['방식','반복','기간','첫 회차','끝 회차','묶음','자체 당첨 묶음','자체 당첨률',*grades,'단독 당첨 묶음','시드당 단독 당첨 회차','단독 당첨률','합산 당첨 묶음','합산 당첨률','자체 계산 확률','단독 계산 확률','합산 계산 확률','합산 4등 이상 확률','합산 3등 이상 확률','실험실2 4등 이상','실험실2 3등 이상','합산 추가 적중','합산 적중 소실','번호 겹침 조건 완화',*['세 방식 '+g for g in grades],'고정 1과3 당첨 묶음']
    output('기본비교.csv',cols,[summary[k,w] for w in periods for k in keys])
    output('반복별비교.csv',cols,allrows)
    output('고정실험실.csv',['방식','기간','당첨 묶음','당첨률',*grades],fixedrows)
    output('구간별.csv',['방식','시작','끝','자체 당첨률','단독 당첨 묶음','합산 당첨률',*grades],parts)
    output('회차별.csv',['방식','회차','자체 당첨 묶음','단독 당첨 묶음','합산 당첨 묶음',*grades,'합산 계산 확률'],daily)
    output('단일시드단독회차.csv',['방식','시드','회차',*grades],dates)
    output('상위등수.csv',['방식','시드','회차','게임','등수','단독 여부','원천','원래 위치'],high)
    intervals(res)
    save(out/'집계.json',dict(at=clock(time.time()),checked=checks,lock=digest('records/locked.json'),graded=126*150*120,files={str(f):digest(f) for f in out.glob('*.csv')}))
    print(clock(time.time()),checks)
if __name__=='__main__':judge()
