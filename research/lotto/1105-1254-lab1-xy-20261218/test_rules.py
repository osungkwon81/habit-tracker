from config import *
def code(tag,i):return str(store/f"{tag}{i}")
def grids(tag,i):
    f=code(tag,i)
    meta=read(f+'.json')
    for path,d in meta['proof'].items():assert sha(path)==d
    ix=np.fromfile(f+'.sel','u1').reshape(len(groups[i]),150,-1)
    assert ix.shape[-1]==len(configurations())
    return ix-4,meta
def temporal(a,ref):
    t=np.diff(a,axis=1);n=a.shape[0]
    mean=a.mean(axis=(0,1))
    delta=mean-ref
    tt=a.reshape(n,3,50,-1,2).mean(axis=(0,2))
    slopes=np.diff(tt,axis=0)
    up=(t>0).all(-1)
    held=up[:,:-1]&(a[:,2:]>a[:,:-2]).all(-1)
    return dict(mean=mean*100/N,delta=delta*100/N,up=up.sum((0,1)),held=held.sum((0,1)),periods=tt.transpose(1,0,2)*100/N,trend=(slopes>0).all(axis=(0,2)),minSlope=slopes.min(axis=(0,2))*100/N)
def execute(tag,i,src,ref):
    f=code(tag,i)
    if Path(f+'.json').is_file():grids(tag,i);return
    cohort=len(src);z=load(tag,i)
    vals=z['options']['v']
    sigma=np.sqrt(z['basis']['second'].mean()/N-mu**2)
    raw=np.concatenate([ref[:,:,:4]['v'],vals],axis=2).astype('<i4')
    cfg=read(store/'plan.json')
    for file,h in cfg['proof'].items():assert sha(file)==h
    dest=f+'.sel'
    subprocess.run(['./choose',str(store/'cfg.txt'),dest],input=np.array([cohort,raw.shape[2]],'i4').tobytes()+raw.tobytes(),check=True)
    ix=np.fromfile(dest,'u1').reshape(cohort,150,-1)
    assert ix.shape[-1]==cfg['count'] and ix.min()>=4
    labels=configurations()
    data={}
    for a in range(0,len(labels),20):
        v=ix[:,:,a:a+20]
        y=raw[np.arange(cohort)[:,None,None],np.arange(150)[None,:,None],v]
        u=temporal(y,raw[:,:,3].mean((0,1)))
        for key,k in zip(['x1','x10','w'],[3,2,1]):
            d=y-raw[:,:,k,None]
            u[key]=(d>=0).all(-1).sum((0,1));u[key+'strict']=(d>0).all(-1).sum((0,1))
            u[key+'seeds']=(d.mean(1)>0).all(-1).sum(0)
        for j,label in enumerate(labels[a:a+20]):
            obj={name:entry[j] for name,entry in u.items()}
            obj['digest']=hashlib.sha256(v[:,:,j].tobytes()).hexdigest()
            assert obj['w']==cohort*150
            if label[1] in (0,3):assert obj['x1']==cohort*150
            data[tag+'-'+label[0]]=obj
    files=[store/'plan.json',dest,'test_rules.py',f'runs/{tag}/plan.json']
    save(f+'.json',dict(time=time.time(),tag=tag,sd=sigma,rows=data,proof={str(path):sha(path) for path in files}))
    best=max(data,key=lambda k:min(data[k]['delta']))
    print(tag,i,'sd',round(sigma,3),best,data[best]['delta'].round(5),'trend',sum(a['trend'] for a in data.values()),'up',max(a['up'] for a in data.values()),int(time.time()),flush=True)
def run(tags):
    bank=[source(0),source(1)]
    for tag in tags:
        for i,part in enumerate(['main','extra']):
            while not Path('runs/'+tag+'/'+part+'.json').exists():
                if time.time()>1797598185:raise TimeoutError(tag)
                time.sleep(6)
            execute(tag,i,*bank[i])
if __name__=='__main__':run(sys.argv[1])
