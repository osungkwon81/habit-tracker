from hz import *
import runpy
load=runpy.run_path("generate.py",run_name="hz_originals")["load"]
tags="HABC"
def mixrules():
    return [(f'{g}{m}-{w}-{j}-{c}',g,m,w,b,c) for g in range(6) for m in range(8) for w in [25,30,35,45,60] for j,b in enumerate([180,900,4200,30000]) for c in (120,480,1800)]
def imports():
    a=read('등록.json')['keys']
    first={r[0]:r[1:] for r in f.rulebook()}
    second={r[0]:r[1:] for r in f.listing()}
    return [(k,*first[k[2:]]) for k in a if k[0]!='J']+[(k,*second[k[2:]]) for k in a if k[0]=='J']
def params():return [r[0] for r in imports()]+[r[0] for r in mixrules()]
def register():
    presets=imports();assert len(presets)==298
    table('압축규칙',[['ID','하한','누적조건','합산비중','동반가점','투표가점']]+mixrules())
    for tag,group in [('pair',presets[:283]),('ledger',presets[283:]),('vote',mixrules())]:
        with open(f'sel/{tag}.txt','x') as fp:
            for r in group:print(*r[1:],file=fp)
    files=['등록.json','hz_rules.py','vote','vote.cpp','sel/pair.txt','sel/ledger.txt','sel/vote.txt',td/'pair',td/'ledger']
    save('sel/등록.json',dict(time=time.time(),tags=tags,origin=len(presets),mixed=len(mixrules()),files={str(w):sha(w) for w in files}))
def data(t,i):
    x=load(t,i);r=source(i)[1]
    return np.concatenate([r,x['options']],axis=2),x['basis']
def path(t,i):return Path('sel')/f'{t}{i}.bin'
def get(t,i):
    file=path(t,i);m=read(file.with_suffix('.json'))
    assert m['proof']==sha(file)
    return np.fromfile(file,'u1').reshape(len(groups[i]),150,-1),m
def run(t,i):
    for f0,h in read('sel/등록.json')['files'].items():assert sha(f0)==h
    a,basis=data(t,i);n=len(a);v=a['v']
    pri=v[:,:,:7];ref=pri[:,:,5:7];target=ref.mean((0,1)).max(0)
    q=np.concatenate([pri[:,:,:5],v[:,:,7:]],axis=2)
    oldbuf=np.asarray([n,q.shape[2]],'i4').tobytes()+q.tobytes()
    arrays=[]
    for exe,count in [('pair',283),('ledger',15)]:
        dest=Path('sel')/f'{t}{i}.{exe}'
        subprocess.run([str(td/exe),f'sel/{exe}.txt',str(dest)],input=oldbuf,check=True)
        arrays.append(np.fromfile(dest,'u1').reshape(n,150,count)+2)
    oldix=np.concatenate(arrays,axis=2)
    z=np.empty((n,150),dtype=[('v','i4',(v.shape[2],2)),('ix','u1',298)])
    z['v']=v;z['ix']=oldix
    dest=Path('sel')/f'{t}{i}.vote'
    subprocess.run(['./vote','sel/vote.txt',str(dest)],input=np.asarray([n,v.shape[2]],'i4').tobytes()+z.tobytes(),check=True)
    ix=np.concatenate([oldix,np.fromfile(dest,'u1').reshape(n,150,len(mixrules()))],axis=2)
    assert ix.min()>=7 and ix.max()<v.shape[2]
    file=path(t,i)
    with file.open('xb') as fp:ix.tofile(fp)
    memo={};metrics={};idx=np.arange(n)[:,None],np.arange(150)[None,:];aliases=[]
    for j,rule in enumerate(params()):
        sig=hashlib.sha256(ix[:,:,j].tobytes()).digest()
        if sig not in memo:
            y=v[(*idx,ix[:,:,j])]
            avg=y.mean((0,1));period=y.reshape(n,3,50,2).mean((0,2))*100/N
            step=np.diff(period,axis=0);d=np.diff(y,axis=1)
            k=t+'-'+rule;memo[sig]=k
            metrics[k]=dict(col=j,avg=avg*100/N,delta=(avg-target)*100/N,period=period,both=bool(step.min()>0),worst=step.min(),rise=(d.min(-1)>0).sum(),fall=(d.max(-1)<0).sum(),h=(y>=ref[:,:,1]).all(-1).sum(),g=(y>=ref[:,:,0]).all(-1).sum())
        aliases.append(memo[sig])
    save(file.with_suffix('.json'),dict(time=time.time(),sd=np.sqrt(basis['second'].mean()/N-mu**2),proof=sha(file),metrics=metrics,aliases=aliases))
    print(t,i,len(metrics),sum(v['both'] for v in metrics.values()),max(min(v['delta']) for v in metrics.values()),int(time.time()),flush=True)
if __name__=='__main__':
    register()
    for t in tags:
        for i in (0,1):
            while t!='H' and not (Path('runs')/t/f'part{i}.json').is_file():
                if time.time()>end-90:raise TimeoutError(t)
                time.sleep(3)
            run(t,i)
