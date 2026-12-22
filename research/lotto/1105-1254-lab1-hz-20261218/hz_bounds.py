from hz_pick import *
import tempfile
def cap(v,target):
    v=v.reshape(-1,v.shape[-2],2)
    lo=0;hi=1000000;highest=float('inf')
    for it in range(21):
        mid=(lo+hi)//2
        wt=np.array([mid,1000000-mid],'i8')
        scores=v@wt
        a=scores.argmax(1)
        diff=v[np.arange(len(v)),a].mean(0)-target
        upper=(scores.max(1).mean()-target.dot(wt))/1e6*100/N
        if upper<highest:highest=upper;w=mid/1e6
        if diff[0]>diff[1]:hi=mid
        else:lo=mid
    return [highest,w]
def limits(i):
    s,r=source(i);target=r['v'][:,:,5:7].mean((0,1)).max(0)
    result=[];mats=[]
    for t in tags:
        v=load(t,i)['options']['v']
        size=1+int((v[:,:,:,0]!=v[:,:,:1,0]).sum(2).max())
        mats.append(v[:,:,:size].copy())
    for t,v in [*zip(tags,mats),('전체',np.concatenate(mats,axis=2))]:
        alt=np.concatenate([v[:,:50],v[:,100:],v[:,100:]],axis=1)
        a=cap(alt,target);b=cap(v,target)
        result.append([t,*a,*b])
    print(i,result[-1],int(time.time()),flush=True)
    table(['','추가'][i]+'상승한계',['원본 동반상승시최소개선상한%p 자체비중 최소개선상한%p 자체비중'.split()]+result)
    return result
def compare_votes(p,i):
    s,r=source(i);n=len(s);tr=old.truth()[:,0]
    other=np.bitwise_count(s['anchor']&tr[None,:,None]).max(-1)>=3
    keys=list(dict.fromkeys([p['goals'][k] for k in ['main','maxgain','least']]))
    q=[]
    for k in keys:
        t=k[0];ix,z=get(t,i)
        col=p['stats'][k]['col']
        v,h=data(t,i)
        rule=mixrules()[col-298];assert k==t+'-'+rule[0]
        a=np.empty((n,150),dtype=[('v','i4',(v.shape[2],2)),('ix','u1',298)])
        a['v']=v['v'];a['ix']=ix[:,:,:298]
        with tempfile.TemporaryDirectory(dir='sel') as tmp:
            f=Path(tmp)/'controls.txt'
            with f.open('x') as fp:
                for c in (0,rule[-1]):print(*rule[1:-1],c,file=fp)
            dest=f.with_suffix('.bin')
            inp=np.asarray([n,v.shape[2]],'i4').tobytes()+a.tobytes()
            subprocess.run(['./vote',str(f),str(dest)],input=inp,check=True)
            picked=np.fromfile(dest,'u1').reshape(n,150,2)
            assert np.array_equal(picked[:,:,1],ix[:,:,col])
            for cut in (50,100):
                tmp1=Path(tmp)/str(cut)
                b=a.copy();b[:,cut:]=a[:,cut:][:,::-1]
                subprocess.run(['./vote',str(f),str(tmp1)],input=inp[:8]+b.tobytes(),check=True)
                assert np.array_equal(np.fromfile(tmp1,'u1').reshape(n,150,2)[:,:cut],picked[:,:cut])
        for j in range(2):
            data0=v[np.arange(n)[:,None],np.arange(150)[None,:],picked[:,:,j]]
            y=data0['v'].astype('i8');diff=np.diff(y,axis=1)
            hit=np.bitwise_count(data0['g']&tr[None,:,None]).max(-1)>=3
            q.append([k,'가점' if j else '제외',*y.mean((0,1))*100/N,(diff.min(-1)>0).mean()*100,(diff.max(-1)<0).mean()*100,hit.mean()*100,(hit&~other).sum()/n,(hit|other).mean()*100,(picked[:,:,0]!=picked[:,:,1]).sum()])
    table(['','추가'][i]+'투표효과',['후보 투표 자체확률 합산확률 동반상승 동반하락 자체적중 단독 합산적중 교체수'.split()]+q)
if __name__=='__main__':
    p=plan();tests=[]
    for i in (0,1):
        compare_votes(p,i);tests.append(limits(i))
    save(out/'상한.json',dict(time=time.time(),results=tests,source=sha('hz_bounds.py')))
