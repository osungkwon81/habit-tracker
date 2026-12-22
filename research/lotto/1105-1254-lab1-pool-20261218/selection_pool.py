from blend_pool import *
from itertools import product
order=tags+'X'
plans=Path('rules')
weights=[(0,x,y) for x,y in [(1,0),(0,1),(1,1),(2,1),(1,2),(1,3),(1,4),(1,5),(1,6),(1,8),(1,10),(1,12),(1,16),(1,24),(1,40),(1,80),(4,1),(8,1),(2,3),(2,5),(2,7),(3,4)]]
weights+=[(1,x,y) for x,y in [(1,1),(1,2),(1,4),(1,8),(1,16),(2,1),(4,1)]]
weights+=[(2,x,y) for x in [815,1630,3300,6600] for y in [1,5]]
weights+=[(3,x,y) for x in [320,815,1630,3300] for y in [2,8,32]]
def specs(tag):
    names=[];pars=[]
    for (k,guard),(t,tm),(j,(m,x,y)) in product(enumerate('SBJAF'),enumerate('NUHT'),enumerate(weights,1)):
        if tag=='U' and guard!='F':continue
        names.append(f'{tag}-{guard}{tm}{j:02d}');pars.append([k,t,m,x,y])
    return names,pars
def prefix(t,part):return str(plans/(t+'_'+part))
def which(tag):return order if tag=='X' else tag
def slots(tag,part):
    s=original(part)
    items=[s['refs']]
    for t in which(tag):items.append(grids(t,part)['items'])
    return s,np.concatenate(items,axis=-1)
def get(tag,part):
    fn=prefix(tag,part)
    proof=read(fn+'.json')
    for f,h in proof['sources'].items():assert sha(f)==h,f
    h=np.fromfile(fn+'.pick','<u2').reshape(len(groups[int(part=='extra')]),150,-1)
    return proof,h
def runone(tag,part):
    t0=time.time()
    d=Path('runs')/tag
    n=len(groups[int(part=='extra')])
    pre=prefix(tag,part)
    width=read(d/'plan.json')['width']
    ids,pars=specs(tag)
    param=pre+'.params';target=pre+'.pick';temp=pre+'.scores'
    with open(param,'x') as f:
        for row in pars:print(*row,file=f)
    src,info=slots(tag,part)
    v=info['v'].copy()
    del info
    with open(temp,'xb') as f:
        np.array([n,v.shape[2]],'i4').tofile(f);v.tofile(f)
    subprocess.run(['./policy',temp,param,target,'0' if tag=='U' else '1'],check=True)
    h=np.fromfile(target,'<u2').reshape(n,150,len(ids))
    assert h.min()>=(4 if tag=='U' else 1)
    off=v.shape[2]-width
    names=[f'{tag}-D{k+1:02d}' for k in range(width)]+ids
    pick=np.concatenate((np.broadcast_to(np.arange(off,off+width,dtype='u2'),(n,150,width)),h),axis=2)
    report={};lookup={}
    def put(j,b):report[names[j]]=b
    for i in range(0,len(names),64):
        y=pick[:,:,i:i+64]
        a=v[np.arange(n)[:,None,None],np.arange(150)[None,:,None],y]
        gap=a-v[:,:,3:4]
        safe=(gap>=0).all(-1)
        rise=(np.diff(a,axis=1)>0).all(-1)
        held=rise[:,:-1]&(a[:,2:]>a[:,:-2]).all(-1)
        desc=(np.diff(a,axis=1)<0).all(-1)
        avg=gap.mean((0,1));both=(gap>0).all(-1)
        diff=np.diff(a.reshape(n,3,50,-1,2).mean((0,2)),axis=0)
        stats=list(zip(safe.sum((0,1)),both.sum((0,1)),rise.sum((0,1)),held.sum((0,1)),desc.sum((0,1)),avg,gap.min((0,1)),(diff>0).all((0,2))))
        for j,(sf,bt,up,kept,down,g,minima,tr) in enumerate(stats):
            k=names[i+j]
            if k[2] in 'SB':assert sf==n*150
            if k[2]=='A':assert minima[0]>=0
            if k[2]=='J':assert minima[1]>=0
            report[k]=dict(safe=sf,both=bt,up=up,held=kept,down=down,delta=g,lowest=minima,trend=bool(tr))
    eligibility=[k for k in report if k[2] in 'SB']
    high=max(eligibility or list(report),key=lambda k:(min(report[k]['delta']),report[k]['delta'][1],report[k]['delta'][0],report[k]['up']))
    files=[target,temp,param,'policy','policy.cpp','selection_pool.py',d/'plan.json','원본과선발.md','실험계획.md']
    save(pre+'.json',dict(tag=tag,part=part,width=width,count=len(report),winner=high,offset=off,rows=report,time=time.time(),sources={str(p):sha(p) for p in files}))
    print(part,tag,len(report),high,np.round(report[high]['delta']*100/N,6),report[high]['both'],round(time.time()-t0,2),int(time.time()),flush=True)
if __name__=='__main__':
    plans.mkdir()
    queue=[(t,p) for t in order for p in ['main','extra']]
    while queue:
        ready=[(t,p) for t,p in queue if (Path('runs')/t/(p+'.json')).exists()]
        if not ready:
            if time.time()>1797595950:raise TimeoutError(queue)
            time.sleep(6)
            continue
        for tag,part in ready:
            runone(tag,part)
            queue.remove((tag,part))
    out=[]
    for tag in order:
        ids,pars=specs(tag)
        width=read(Path('runs')/tag/'plan.json')['width']
        for j in range(width):
            label=f'{tag}-D{j+1:02d}';p=j-(width-10)
            note='원본 전용 후보' if p<0 else ('공통 압축 가중치 '+str([1,2,3,5,9][p//2])+(' 교체 후' if p%2 else ' 교체 전'))
            out.append([label,'경로','직접',note,'',''])
        for k,(guard,tm,m,x,y) in zip(ids,pars):
            out.append([k,'SBJAF'[guard],'NUHT'[tm],['x자체+y합산','작은 값(x자체와 y합산)','min(자체와 x)+y합산','y*min(합산과 x)+자체'][m],x,y])
    write('선발표',[['설정','하한','추세','평가기준(두 값은 W-F7-S10 대비 당첨결과수 변화, 동률은 합산·자체·앞선 후보)','x','y']]+out)
    save(plans/'complete.json',dict(time=time.time(),count=len(out)))
