from generate import *
BASE=['기존','D-V','R32']
added=['F27','F29','F30','F31','F32','H30','H31','H32']
src=BASE+['R15','R24','R27','R29','R30','R31']+added
policies=[(g,i) for g in 'SWUXN' for i in range(1,6)]+[('S',i) for i in range(6,11)]
names=BASE+added+[g+str(i) for g,i in policies]
assert len(names)==41 and len(src)==17
def inputs(seq):
    vals=[];tickets=[];anchor=[]
    for p in seq:
        x,base,old,m=get(p)
        for key,target in [('wins',vals),('games',tickets)]:
            target.append(np.concatenate([base[key][:,[0,2]],old[key][:,[6,0,1,2,3,4,5]],m[key]],axis=1))
        anchor.append(x[:,3:])
    return np.stack(anchor),np.stack(vals),np.stack(tickets)
def choose(seq):
    x,v,g=inputs(seq)
    v=v.astype('i8')
    count=len(seq)
    pick=np.zeros((count,150,len(names)),dtype='u1')
    pick[:,:,:11]=np.array([0,1,2,*range(9,17)])
    value=np.zeros((count,150,len(names),2),dtype='i8')
    value[:,:,:11]=v[:,:,[0,1,2,*range(9,17)]]
    cases=len(policies)
    ids=np.arange(len(src))[None,None,:]
    tag=np.array([g for g,i in policies])[None,:,None]
    idx=np.array([i for g,i in policies])[None,:,None]
    first=np.arange(count)[:,None]
    rec=np.isin(ids,[2,3,4,5,6,7,8,14,15,16])
    for t in range(150):
        a=v[:,t,None,:,0];j=v[:,t,None,:,1]
        pa,pj=(np.split(value[:,t-1,11:],2,axis=-1) if t else (a[:,:,2:3],j[:,:,2:3]))
        ra=a[:,:,2:3];rj=j[:,:,2:3];du=a[:,:,1:2]
        eligible=(ids>0)&np.where(tag=='S',(a>=ra)&(j>=rj),np.where(tag=='W',a>=ra,np.where(tag=='U',a>=du,np.where(tag=='N',rec&(a>=pa),True))))
        assert eligible.any(-1).all()
        delta=np.minimum(a-pa,j-pj)
        floor=np.where(idx==4,815,np.where(idx==5,2444,1))
        level=np.where((idx>=9)|(t==0),0,np.where(delta>=floor,3,np.where(delta>0,2,np.where(delta==0,1,0))))
        best=np.where(eligible,level,-1).max(-1,keepdims=True)
        valid=eligible&(level==best)
        n=min(5,t)
        recent=value[:,t-n:t,11:].sum(1) if t else None
        priorMean=np.minimum(n*a-recent[:,:,0,None],n*j-recent[:,:,1,None]) if t else np.minimum(a-ra,j-rj)
        score=np.broadcast_to(j,(count,cases,len(src))).copy()
        for i,q in [(2,delta),(3,a+j),(6,np.minimum(a-ra,j-rj)),(7,priorMean),(8,j+4*np.minimum(delta,815)),(10,np.minimum(a-ra,j-rj))]:
            score=np.where(idx==i,q,score)
        rank=score*10000000+j
        pos=np.where(valid,rank,-10**17).argmax(-1)
        pick[:,t,11:]=pos
        value[:,t,11:]=v[first,t,pos]
    assert (pick[:,:,11:]!=0).all()
    safe=(value>=value[:,:,2:3]).all(-1)
    for i,k in enumerate(names):
        if k.startswith('S'):assert safe[:,:,i].all()
        if k.startswith(('N','H')):assert (np.diff(value[:,:,i,0],axis=1)>=0).all()
    assert all(np.all(pick[:,0,11:]!=0) for _ in [0])
    return pick,value
def run(seq,tag):
    while not Path(f'runs/{seq[-1]}.json').exists() and time.time()<1797514530:time.sleep(1)
    dest=Path(tag+'.npz')
    x,y=choose(seq)
    with dest.open('xb') as stream:np.savez_compressed(stream,pick=x,counts=y.astype('i4'))
    save(tag+'.json',dict(source=src,candidates=names,seq=seq,sha=sha(dest),end=time.time()))
    print(tag,x.shape,int(time.time()),flush=True)
if __name__=='__main__':
    save('policy.json',dict(files={s:sha(s) for s in ['설계.md','선발.md','select_joint.py','inputs.json']},time=time.time()))
    run(group1,'main');run(group2,'extra')
