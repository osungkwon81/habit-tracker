from base import *
import csv
from itertools import product
CELL=np.dtype([('area','<i4',7),('blocks','<u2',26),('picks','<u2',(7,10))])
FMT=np.dtype([('deck','<u8',12000),('variance','<f8'),('options',CELL,6)])
assert CELL.itemsize==220 and FMT.itemsize==97328
names=['M021','M3','M7','Q','QV','QM','MC']
cs=list(product(range(6),range(6),range(7)))
def title(t):return f'A{t[0]}B{t[1]} + '+names[t[2]]
def rows_csv(key,v):
    with (HERE/(key+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(v)
def grouped(p,a,b,tag):
    for pp in range(p,p+4):
        f=WORK/f'{tag}-{pp}.raw'
        assert f.stat().st_size==(b-a+1)*6*FMT.itemsize
        yield pp,f,np.memmap(f,mode='r',dtype=FMT,shape=(b-a+1,6))
def read(tag):
    start=time.monotonic()
    p,a,b,_=EXT[tag]
    prev=np.load(verified(tag+'-pools.npz'))
    old=np.load(verified(tag+'-results.npz'));index=old['cases'].tolist().index(27)
    rounds=old['rounds'];n=len(rounds);assert n==4*(b-a+1)
    raw=np.empty((n,6,5),'u2');subs=np.empty((n,6,6,5),'u2')
    areas=np.empty((n,6,6,7),'i4')
    grades=np.empty((*areas.shape,10),'u1')
    games=np.empty( grades.shape,'u8')
    var=np.empty((n,6));proof={}
    for pp,path,x in grouped(p,a,b,tag):
        rows=b-a+1
        j=(pp-p)*rows;s=slice(j,j+rows);r=rounds[s]
        proof[pp]=digest(path)
        d=x['deck'];o=x['options']
        assert np.all(np.bitwise_count(d)==6) and np.max(d)<(1<<45)
        var[s]=x['variance'];areas[s]=o['area']
        raw[s]=num(results(d,r))
        picks=o['picks']
        assert np.all(np.diff(np.sort(picks,axis=-1),axis=-1)>0) and np.max(picks)<260
        ix=o['blocks']
        assert np.all(np.diff(np.sort(ix,axis=-1),axis=-1)>0) and np.max(ix)<1200
        sub=d.reshape(rows,6,1200,10)[np.arange(rows)[:,None,None,None],np.arange(6)[None,:,None,None],ix].reshape(rows,6,6,260)
        subs[s]=num(results(sub,r))
        games[s]=np.take_along_axis(sub[:,:,:,None,:],picks,axis=-1)
        grades[s]=results(games[s],r)
        assert (subs[s]<=raw[s][:,:,None,:]).all()
        assert (num(grades[s])<=subs[s][:,:,:,None,:]).all()
        assert (np.diff(np.sort(games[s],axis=-1),axis=-1)>0).all()
        eq=np.all(games[s][:,:,:,3:6]==sub[:,:,:,None,:10],axis=-1)
        assert np.all(eq[:,0,0,0])
        assert np.all(areas[s][:,:,:,3:6]==AREAK)
        assert np.all(areas[s][:,:,:,6]==np.max(areas[s][:,:,:,:3],axis=-1))
    assert np.all(var[:,0]>=var[:,2]) and np.all(var[:,2]>=var[:,3]) and np.all(var[:,4]>=var[:,5])
    assert np.allclose(var[:b-a+1,0],prev['var'][:,6]) if p==2 else True
    assert np.array_equal(raw[:,0],prev['raw'][:,6])
    assert np.array_equal(subs[:,0,0],prev['stage'][:,27])
    for k,m in [(0,0),(3,2)]:
        assert np.array_equal(games[:,0,0,k],old['games'][:,index,m])
        assert np.array_equal(grades[:,0,0,k],old['grades'][:,index,m])
        assert np.array_equal(areas[:,0,0,k],old['fair'][:,index,m])
    with (HERE/(tag+'-inputs.json')).open('x') as f:json.dump(proof,f,indent=1)
    save(tag,raw=raw,sub=subs,games=games,grades=grades,fair=areas,rounds=rounds,var=var)
    print('matched P6, T3, M021, Q',tag,n,'elapsed',round(time.monotonic()-start,1),time.strftime('%H:%M:%S'),flush=True)
def metric(d,sel):
    raw=d['raw'][sel].sum(-1);fair=d['fair'][sel]
    hits=(d['grades'][sel]>0).any(-1)
    return (hits.mean(0),fair.mean(0)*100/D,raw.mean(0),raw.std(0,ddof=1),np.sqrt(d['var'][sel].mean(0)))
def lock():
    d=np.load(HERE/'learn.npz')
    v=metric(d,d['rounds']<=900);t=metric(d,d['rounds']>900)
    def key(x,c):return (-x[0][c],-x[1][c],x[4][c[0]],title(c))
    allowed=[a for a in range(1,6) if v[3][a]<v[3][0] and v[4][a]<v[4][0]]
    valid=[c for c in cs if c[0] in allowed]
    groups=[[c for c in valid if c[2] in (0,1,2,6)],[c for c in valid if c[2] in (3,4,5)],[c for c in valid if v[1][c]>=v[1][0,0,0]]]
    top=[sorted(g,key=lambda c:key(v,c))[:5] for g in groups]
    winners=[min(g,key=lambda c:key(t,c)) for g in top if g]
    fixed={'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),'allowed':allowed,'top':top,'winners':winners,'labels':list(map(title,winners)),
        'sources':{k:digest(HERE/k) for k in ['계획.md','model.cpp','compile_model.py','generate.py','evaluate.py','base.py','learn.npz','build.json']}}
    with (HERE/'lock.json').open('x') as f:json.dump(fixed,f,indent=2,ensure_ascii=False)
    out=[['설정','601~900 적중률%','901~1000 적중률%','601~900 공정추첨%','901~1000 공정추첨%','탐색 원본 표준편차','탐색 공정추첨 원본 표준편차','원본 통과','상위 5개 포함','선발']]
    for c in cs:out.append([title(c),100*v[0][c],100*t[0][c],v[1][c],t[1][c],v[3][c[0]],v[4][c[0]],int(c in valid),int(any(c in g for g in top)),int(c in winners)])
    rows_csv('선발',out)
    print('selected',fixed['labels'],allowed,'rawSD',np.round(v[3],3).tolist(),'fairSD',np.round(v[4],3).tolist(),flush=True)
if __name__=='__main__':
    for tag in sys.argv[2:]:
        read(tag)
        if tag=='learn':lock()
