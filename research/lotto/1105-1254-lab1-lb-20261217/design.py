import sys,contextlib
from pathlib import Path
old=Path('../1105-1254-lab1-sf-20261217').resolve()
sys.path.insert(0,str(old))
import score as ref
from score import np,root,sha,time,read,save,write,groups,dtype,table,factor,grade,windows
base=['기존','R32','B4','L2']
modes=['W9','W8','W7','U9','U8','U7']
pool=base+['S1','F32']+[k for k in ref.forms if k!='L2']+['A1','A2','A3','A4']+modes
rules=[(k,n,m) for k in 'BSLT' for n in (9,7) for m in range(1,6)]
names=base+modes+[f'{c}{k}{j}' for c,k,j in rules]
def inputs(key):
    with contextlib.chdir(old):
        meta=read('runs/'+key+'.json')
        seq=meta['seq']
        assert sha('runs/'+key+'.npz')==meta['hash']
        with np.load('runs/'+key+'.npz') as f:sel=f['pick'][:,:,meta['names'].index('B4')];b4=f['counts'][:,:,meta['names'].index('B4')]
        anchor,v,g=ref.inputs(seq)
        near=np.stack([np.fromfile(f'runs/{p}.alt',dtype(4,8)) for p in seq])
    for p in seq:assert sha(f'runs/{p}.bin')==Path(f'runs/{p}.sha').read_text()
    fresh=np.stack([np.fromfile(f'runs/{p}.bin',dtype(6,0)) for p in seq])
    src=np.broadcast_to(np.array([ref.pool.index(k) if k!='B4' else 0 for k in pool[:17]]),(len(seq),150,17)).copy();src[:,:,2]=sel
    idx=(np.arange(len(seq))[:,None,None],np.arange(150)[None,:,None],src)
    val=np.concatenate([v[idx],near['wins'],fresh['wins']],axis=2).astype('i8')
    gg=np.concatenate([g[idx],near['games'],fresh['games']],axis=2)
    assert np.array_equal(val[:,:,2],b4) and len(pool)==val.shape[2]
    assert (np.bitwise_count(gg)==6).all() and (np.diff(np.sort(gg,axis=-1),axis=-1)>0).all()
    same=(gg[:,:,:,:,None]==gg[:,:,3,None,None,:]).any(-1).sum(-1)
    assert (same[:,:,-6:]==[9,8,7,9,8,7]).all()
    assert (val[:,:,-3:,0]>=val[:,:,3:4,0]).all()
    return seq,anchor,val,gg,same
def choose(key):
    seq,x,v,g,same=inputs(key);n=len(seq)
    pick=np.zeros((n,150,len(names)),dtype='u1')
    pick[:,:,:10]=[0,1,2,3,*range(21,27)]
    z=np.zeros((*pick.shape,2),dtype='i8')
    z[:,:,:10]=v[:,:,[0,1,2,3,*range(21,27)]]
    c,k,m=[np.array(x)[None,:,None] for x in zip(*rules)]
    j=np.arange(len(pool))[None,None,:];ri=np.arange(n)[:,None]
    for t in range(150):
        a=v[:,t,None,:,0];b=v[:,t,None,:,1];u=same[:,t,None,:]
        def floor(i):return (a>=a[:,:,i:i+1])&(b>=b[:,:,i:i+1])&(j!=0)
        B,S,L=floor(2),floor(4),floor(3)
        both=B&L
        eligible=np.where(c=='B',B,np.where(c=='S',S,np.where(c=='L',L,np.where(both.any(-1,keepdims=True),both,B))))
        qty=np.where(eligible,u,-1).max(-1,keepdims=True)
        ok=eligible&(u>=np.minimum(qty,k))
        if t:
            prev=z[:,t-1,10:]
            d=np.minimum(a-prev[:,:,0,None],b-prev[:,:,1,None])
            level=np.where(d>0,2,np.where(d==0,1,0))
        else:d=0;level=0
        score=np.where(m==1,u*4+level,np.where(m==2,level*12+u,np.where(m==3,level,np.where(m==4,(level+(d>=815))*12+u,u+level))))
        # Two exact probability counts break ties after retention and transition criteria.
        top=np.where(ok,score,-1).max(-1,keepdims=True)
        q=np.where(ok&(score==top),b*10000000+a,-1).argmax(-1)
        assert ok[ri,np.arange(len(rules))[None,:],q].all()
        pick[:,t,10:]=q;z[:,t,10:]=v[ri,t,q]
    ret=same[np.arange(n)[:,None,None],np.arange(150)[None,:,None],pick]
    up=(np.diff(z,axis=1)>0).all(-1).mean((0,1))
    kept=ret.mean((0,1))/10
    quality=2*up*kept/np.maximum(1e-9,up+kept)
    safe=(z>=z[:,:,2:3]).all((0,1,3))
    eligible=[i for i in range(4,len(names)) if safe[i]]
    def best(s):return names[max(eligible,key=lambda i:(s[i],z[:,:,i,1].mean()))]
    report=dict(seq=seq,names=names,quality=quality,protect=[names[i] for i in eligible],winner=best(quality),maxkeep=best(kept),maxup=best(up),paths=len(set(x.tobytes() for x in pick[:,:,4:].transpose(2,0,1))))
    with open(key+'.npz','xb') as f:np.savez_compressed(f,pick=pick,area=z.astype('i4'))
    report['hash']=sha(key+'.npz')
    save(key+'.json',report)
    print(key,report['winner'],report['maxkeep'],report['maxup'],report['paths'],int(time.time()),flush=True)
if __name__=='__main__':
    save('inputs.json',dict(start=1797515596,stop=1797515896,hashes={f:sha(f) for f in ['실험계획.md','선발.md','design.py','run.py','swap.cpp','swap',str(old/'scratch/cross.inc'),str(ref.cov/'draws.tsv')]}))
    for seq,key in zip(groups,['main','extra']):
        while not all(Path(f'runs/{p}.sha').exists() for p in seq) and time.time()<1797515840:time.sleep(1)
        choose(key)
