from produce import *
def rulebook():
    return [(f'{g}{m:02d}-{w:02d}-{j}',g,m,w,b) for g in range(10) for m in range(13) for w in [12,20,25,30,35,45,60,90] for j,b in enumerate([0,180,900,4200,1000000]) if (m==0)==(j==0)]
def register():
    rules=rulebook()
    table('압축설정',[['ID','하한','상승조건','합산비중','가점']]+rules)
    with open('selection/book.txt','x') as w:
        for r in rules:print(*r[1:],file=w)
    files=['등록.json','실험계획.md','rules.py','pair.cpp','pair','selection/book.txt',out/'압축설정.csv']
    save('selection/등록.json',dict(time=time.time(),count=len(rules),files={str(f):sha(f) for f in files}))
    print(len(rules),flush=True)
def check():
    for f,h in read('selection/등록.json')['files'].items():assert sha(f)==h,f
def sel(tag,i):return Path(f'selection/{tag}{i}.bin')
def getsel(tag,i):
    f=sel(tag,i);q=read(f.with_suffix('.json'))
    assert sha(f)==q['hash']
    return np.fromfile(f,'u1').reshape(len(groups[i]),150,-1),q
def combined(tag,i):
    _,x=source(i)
    with contextlib.chdir(prev):n=xy.initial(i)[:,:,4:5]
    z=loadset(tag,i)
    return np.concatenate([x,n,z['options']],axis=2),z['basis']
def process(tag,i):
    check();a,h=combined(tag,i)
    secs=time.time()
    v=np.ascontiguousarray(a['v']);rules=rulebook();n=len(v);f=sel(tag,i)
    subprocess.run(['./pair','selection/book.txt',str(f)],input=np.array([n,v.shape[2]],'i4').tobytes()+v.tobytes(),check=True)
    x=np.fromfile(f,'u1').reshape(n,150,-1)
    assert x.shape[2]==len(rules) and x.min()>=5
    idx=np.arange(n)[:,None],np.arange(150)[None,:]
    keep={};sigs={};methods=[]
    standard=v[:,:,2:4].mean((0,1)).max(0)
    floor=(v[:,:,2:4].min(2))
    for j,(code,g,m,w,b) in enumerate(rules):
        y=x[:,:,j]
        digest=hashlib.sha256(y.tobytes()).hexdigest()
        if digest in sigs:
            methods.append(sigs[digest]);continue
        z=v[(*idx,y)]
        if tag=='T' and code in ('001-60-4','102-60-4'):
            assert np.array_equal(z,v[:,:,2 if g==0 else 3]),code
        if g in [0,1,2,3,4,6,7]:
            targets=[v[:,:,1],v[:,:,4],v[:,:,2],v[:,:,3],floor,floor,floor,v[:,:,1]]
            assert (z>=targets[g]).all()
        if g==5:assert ((z[:, :, None]>=v[:,:,2:4]).all(-1).any(-1)).all()
        avg=z.mean((0,1))
        period=z.reshape(n,3,50,2).mean((0,2))*100/N
        growth=np.diff(period,axis=0)
        step=np.diff(z,axis=1)
        key=tag+'-'+code;sigs[digest]=key;methods.append(key)
        keep[key]=dict(j=j,avg=avg*100/N,delta=(avg-standard)*100/N,period=period,both=bool(growth.min()>0),minStep=growth.min(),
            rise=(step.min(-1)>0).sum(),fall=(step.max(-1)<0).sum(),p=(z>=v[:,:,2]).all(-1).sum(),d=(z>=v[:,:,3]).all(-1).sum(),
            x=(z>=v[:,:,1]).all(-1).sum(),guard=(z>=floor).all(-1).sum(),seq=digest)
    for j in [1,2,3]:
        if tag=='T' and j!=1:
            pos=[l[0] for l in rules].index('001-60-4' if j==2 else '102-60-4')
            assert np.array_equal(v[(*idx,x[:,:,pos])],v[:,:,j])
    meta=dict(time=time.time(),sd=np.sqrt(h['second'].mean()/N-mu**2),hash=sha(f),unique=keep,alias=methods)
    save(f.with_suffix('.json'),meta)
    print(tag,i,len(keep),sum(k['both'] for k in keep.values()),round(max(min(q['delta']) for q in keep.values()),7),round(meta['sd'],3),round(time.time()-secs,2),int(time.time()),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='reg':register()
    else:
        for t in sys.argv[1]:
            for i in (0,1):
                while t!='T' and not (Path('runs')/t/f'part{i}.json').exists():
                    if time.time()>end-160:raise TimeoutError(t)
                    time.sleep(4)
                process(t,i)
