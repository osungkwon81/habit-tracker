from generate import *
base=['기존','R32','S1','F32']
forms=['L1','L2','L3','C1','C2','P1','P2','P3','M8','M6','M4','M5']
pool=base+forms
rules=[(c,i) for c in 'BDRFKO' for i in range(1,8)]
names=pool+[c+str(i) for c,i in rules]
N=8145060
factor=100/N
def inputs(seq):
    inp=np.stack([get(p) for p in seq]);fresh=np.stack([new(p) for p in seq])
    vals=np.concatenate((inp['wins'],fresh['wins']),axis=2).astype('i8')
    games=np.concatenate((inp['games'],fresh['games']),axis=2)
    return inp['anchor'],vals,games
def choose(seq):
    n=len(seq);m=len(names)
    x,v,g=inputs(seq)
    overlap=(g[:,:,:,:,None]==g[:,:,3,None,None,:]).any(-1).sum(-1)
    assert (overlap[:,:,3]==10).all() and (overlap[:,:,12]>=8).all()
    coords=np.arange(n)[:,None]
    src=np.arange(16)[None,None,:]
    aidx=np.array([i for c,i in rules])[None,:,None]
    group=np.array([c for c,i in rules])[None,:,None]
    sel=np.zeros((n,150,m),'u1');sel[:,:,:16]=src
    z=np.zeros((n,150,m,2),'i8');z[:,:,:16]=v
    for t in range(150):
        a=v[:,t,None,:,0];j=v[:,t,None,:,1];o=overlap[:,t,None,:]
        def drop(i):return (a>=a[:,:,i:i+1])&(j>=j[:,:,i:i+1])&(src>=2)
        r,s,f=drop(1),drop(2),drop(3)
        both=s&f;keep=r&(o>=7)
        valid=np.where(group=='B',s,np.where(group=='D',np.where(both.any(-1,keepdims=True),both,s),
            np.where(group=='R',r,np.where(group=='F',f,np.where(group=='K',np.where(keep.any(-1,keepdims=True),keep,r),src>=3)))))
        assert valid.any(-1).all()
        prev=z[:,t-1,16:] if t else v[:,t,2:3]
        past=z[:,t-2,16:] if t>=2 else prev
        high=z[:,max(t-5,0):t,16:].max(1) if t else prev
        def margins(ref):return np.minimum(a-ref[:,:,0,None],j-ref[:,:,1,None])
        delta=margins(prev)
        level=np.where((aidx==7)|(t==0),0,np.where((aidx==3)&(delta>=815),3,np.where(delta>0,2,np.where(delta==0,1,0))))
        highscore=np.where(valid,level,-1).max(-1,keepdims=True)
        valid&=(level==highscore)
        q=np.where(aidx==2,delta,np.where(aidx==4,o,np.where(aidx==5,margins(high),np.where(aidx==6,margins(past),j))))
        valid&=q==np.where(valid,q,-10**9).max(-1,keepdims=True)
        k=np.where(valid,j*10000000+a,-1).argmax(-1)
        sel[:,t,16:]=k;z[:,t,16:]=v[coords,t,k]
    assert not (sel[:,:,16:]<2).any()
    for i,(c,num) in enumerate(rules):
        if c!='O':assert (z[:,:,16+i]>=v[:,:,{'B':2,'D':2,'K':1,'R':1,'F':3}[c],:]).all()
    return z.astype('i4'),sel
def run(seq,key):
    while not Path(f'runs/{seq[-1]}.json').exists() and time.time()<1797515350:time.sleep(1)
    for p in seq:
        info=read(f'runs/{p}.json')
        assert info['source']==sha(f'runs/{p}.in') and info['output']==sha(f'runs/{p}.dat')
    z,sel=choose(seq)
    fn='runs/'+key+'.npz'
    with open(fn,'xb') as f:np.savez_compressed(f,counts=z,pick=sel)
    diff=np.diff(z,axis=1);up=(diff>0).all(-1);safe=(z>=z[:,:,2:3]).all(-1)
    order=[i for i in range(4,len(names)) if safe[:,:,i].all()]
    def priority(i):return (-int(up[:,:,i].sum()),-z[:,:,i,1].mean(),-z[:,:,i,0].mean(),i)
    order.sort(key=priority)
    save('runs/'+key+'.json',dict(seq=seq,hash=sha(fn),names=names,order=[names[i] for i in order],time=time.time()))
    print(key,[names[i] for i in order[:4]],int(time.time()),flush=True)
if __name__=='__main__':
    save('selection.json',dict(time=time.time(),files={s:sha(s) for s in ['방식.md','choose.py','manifest.json']}))
    for seq,key in zip(groups,('main','extra')):run(seq,key)
