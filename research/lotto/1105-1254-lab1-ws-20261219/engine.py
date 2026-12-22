from bank import *
import importlib
metric=['연속쌍','4등이상','등수상승','당첨회차']
scale=np.array([2.24,1.18,.54,4.17])
def cells(h):
    w=h>0
    previous=np.zeros_like(h)
    previous[:,1:]=h[:,:-1]
    return np.stack([w&(previous>0),h>=2,(previous>0)&(h>previous),w],axis=-1)
def aggregate(h):
    return cells(h).sum(axis=0,dtype='i2')
def margins(ys,rs):
    diff=ys[:,:,None,:].astype('i4')-rs[:,None,:,:]
    drop=diff.copy()
    for z in [0,2]:drop[:-1,:,:,z]+=diff[1:,:,:,z]
    total=diff.sum(0)
    return total,total-np.maximum(0,drop.max(0))
def quality(worst):
    score=worst/scale
    pair,high,up,hit=score.T
    n=((pair>0)&(high>0)).astype('i4')
    cat=n*(1+((up>=0)&(hit>=0)).astype('i4'))
    return cat,np.minimum(pair,high)+.1*(pair+high+up+hit)
def order(worst):
    category,score=quality(worst)
    return np.lexsort((np.arange(len(score)),-score,-category))
def roll(v,t):
    # Sum of previous t observations. Never includes the current draw.
    cum=np.cumsum(v,axis=1,dtype=float)
    x=np.zeros_like(cum);x[:,1:]=cum[:,:-1]
    if x.shape[1]>t:x[:,t:]-=x[:,:-t].copy()
    return x
def shift(v,k=1):
    x=np.zeros_like(v);x[:,k:]=v[:,:-k];return x
def router(b,h,arr,flags):
    a,z,g=arr.T
    n,t=b.shape;w=len(a)
    run=np.zeros((n,w),'u1');dry=run.copy();prev=run.copy()
    outcome=np.empty((n,t,w),'u1');choice=np.empty((n,t,w),'u2')
    flagset=np.unique(g)
    r=np.arange(n)[:,None]
    for j in range(t):
        opt=np.zeros((n,w),dtype=bool)
        if j:
            for key in flagset:
                if not key:continue
                loc=np.nonzero(g==key)[0]
                if key>=20:v=flags[key][:,j,None]
                elif key==1:v=prev[:,loc]>0
                elif key==2:v=prev[:,loc]==1
                elif key==3:v=prev[:,loc]>=2
                elif key==4:v=run[:,loc]>=2
                elif key==5:v=dry[:,loc]>=1
                elif key==6:v=dry[:,loc]>=2
                elif key==7:v=(prev[:,loc]>0)&~b.anchorwin[:,j-1,None]
                elif key==8:v=~b.anchorwin[:,j-1,None]
                elif key==9:v=(run[:,loc]==1)
                elif key==10:v=(run[:,loc]>0)|((dry[:,loc]==1)&(j>1))
                elif key==11:v=(dry[:,loc]<3)&(j>=3)
                elif key==12:v=(prev[:,loc]>0)|(~b.anchorwin[:,j-1,None])
                elif key==13:v=(dry[:,loc]>=3)
                else:raise ValueError(key)
                opt[:,loc]=v
        chosen=np.where(opt,z,a)
        choice[:,j]=chosen
        prev=h[r,j,chosen];outcome[:,j]=prev
        run=(run+1)*(prev>0);dry=(dry+1)*(prev==0)
    return outcome,choice
def prepare(b,module,design,who=None):
    cards,flags=module.build(b,design,who)
    assert len(cards)==len(design['hands'])
    usable=np.array(sorted({int(l) for i in (range(len(design['rules'])) if who is None else who) for l in design['rules'][i][1:3]}))
    masks=np.stack([cards[j] for j in usable],axis=2)
    assert masks.dtype==np.uint64 and masks.shape==(*b.shape,len(usable),10)
    assert (np.bitwise_count(masks)==6).all() and masks.max()<(1<<45)
    for pos in range(1,10):assert np.all(np.bitwise_count(masks[:,:,:,pos,None]&masks[:,:,:,:pos])<=1)
    g=np.stack([levels(cards[j],b.win).max(-1) for j in usable],axis=-1)
    identity=finger(masks)
    # Compact identities, scoped separately to each draw and seed.
    order0=np.argsort(identity,axis=2)
    x=np.take_along_axis(identity,order0,axis=2)
    code=np.zeros(x.shape,dtype='u2');code[:,:,1:]=np.cumsum(x[:,:,1:]!=x[:,:,:-1],axis=-1)
    here=np.zeros_like(code);np.put_along_axis(here,order0,code,axis=2)
    pos=np.zeros(len(cards),dtype=int);pos[usable]=np.arange(len(usable))
    return masks,g,flags,pos,here
def replay(b,mod,desc,which):
    masks,h,flags,pos,ident=prepare(b,mod,desc,which)
    arr=np.array([desc['rules'][i][1:] for i in which])
    arr[:,:2]=pos[arr[:,:2]]
    outcome,choice=router(b,h,arr,flags)
    pick=masks[np.arange(b.n)[:,None,None],np.arange(b.length)[None,:,None],choice]
    return pick,outcome
def train(b,module,design,progress=True):
    assert b.length==100
    masks,h,flags,pos,ident=prepare(b,module,design)
    rules=design['rules']
    R=aggregate(b.ref[:,:,:3])
    alltot=[];allmin=[];allraw=[];signatures=[];hs=[]
    for i in range(0,len(rules),640):
        arr=np.array([r[1:] for r in rules[i:i+640]])
        arr[:,:2]=pos[arr[:,:2]]
        outcome,choice=router(b,h,arr,flags)
        x=aggregate(outcome);a,y=margins(x,R)
        allraw.append(x.sum(0));alltot.append(a);allmin.append(y)
        v=ident[np.arange(b.n)[:,None,None],np.arange(b.length)[None,:,None],choice]
        ids=np.ascontiguousarray(v.transpose(2,0,1))
        signatures.extend(hashlib.sha256(row.tobytes()).digest() for row in ids)
        hs.extend(hashlib.sha256(row.tobytes()).digest() for row in np.ascontiguousarray(outcome.transpose(2,0,1)))
        if progress and (i%6400==0):print('processed',i+len(arr),len(rules),stamp(),flush=True)
    return dict(raw=np.concatenate(allraw),base=R.sum(0),delta=np.concatenate(alltot),loo=np.concatenate(allmin),sig=np.asarray(signatures,dtype='V32'),h=np.asarray(hs,dtype='V32'),n=b.n)
def save_train(folder,name,results):
    with (folder/(name+'.npz')).open('xb') as fp:np.savez_compressed(fp,**results)
def load_train(folder,name):
    with np.load(folder/(name+'.npz')) as npz:return dict(npz)
def getphase(stage):
    return importlib.import_module('phase'+str(stage))
def register(stage):
    mod=getphase(stage)
    dest=path(stage);dest.mkdir(exist_ok=True)
    prev=None
    if stage>1:prev=sha(path(stage-1)/'점검.json')
    d=mod.design()
    assert len({z[0] for z in d['rules']})==len(d['rules'])
    files=['ws.py','bank.py','engine.py','selection.md','기준확인.json','등록.json',*d.get('sources',[]),f'phase{stage}.py']
    save(dest/'설정.json',dict(stamp=stamp(),time=time.time(),stage=stage,previous=prev,source={z:sha(z) for z in files},**d))
    print('registered',stage,len(d['rules']),len(d['hands']),stamp(),flush=True)
def fit(stage,new):
    dest=path(stage);module=getphase(stage)
    info=read(dest/'설정.json')
    for k,v in info['source'].items():assert sha(k)==v,(k,v)
    b=Bank(stage if new else 0)
    stats=train(b,module,info)
    name='재생성' if new else '기본'
    save_train(dest,name,stats)
    worst=stats['loo'].min(1)/b.n
    rank=order(worst)
    num=len(np.unique(stats['sig']))
    summary=dict(time=time.time(),stamp=stamp(),name=name,n=b.n,unique=num,rows=len(rank),reference=stats['base'],top=int(rank[0]),label=info['rules'][rank[0]][0],worst=worst[rank[0]],topcount=stats['raw'][rank[0]],pass2=int((quality(worst)[0]>0).sum()),pass4=int((quality(worst)[0]==2).sum()),archive=sha(dest/(name+'.npz')),setup=sha(dest/'설정.json'))
    save(dest/(name+'.json'),summary)
    print('done',name,num,summary['label'],summary['worst'],summary['pass2'],summary['pass4'],stamp(),flush=True)
if __name__=='__main__':
    stage=int(sys.argv[1]);step=sys.argv[2]
    if step=='open':register(stage)
    if step in ('open','original'):fit(stage,False)
    if step=='fresh':fit(stage,True)
