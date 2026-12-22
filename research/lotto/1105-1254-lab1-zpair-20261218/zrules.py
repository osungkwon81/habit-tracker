from zgen import *
def path(t,i):return Path('sel')/f'{t}{i}.bin'
def vote():
 return [r for r in hz.mixrules() if r[1] in (0,1,5) and r[2] in (0,1,2,5,7) and r[3] in (25,30,35,45) and r[5] in (120,1800)]
def slope():
 return [(f'S{m}-{w}-{b}-{e}',m,w,b,e) for m in range(10) for w in [25,30,35,45] for b in (0,180,900,4200,30000) for e in (5,30,90)]
def register():
 with contextlib.chdir(hzdir):presets=hz.imports()
 assert len(presets)==298
 for tag,sets in [('pair',presets[:283]),('ledger',presets[283:]),('vote',vote()),('slope',slope())]:
    with open(f'sel/{tag}.txt','x') as fp:
      for r in sets:print(*r[1:],file=fp)
 for tag in ('pair','ledger'):assert sha(f'sel/{tag}.txt')==sha(hzdir/f'sel/{tag}.txt')
 a=presets+vote()+slope()
 files=['등록.json','zrules.py','slope','slope.cpp',hzdir/'vote',hzdir/'vote.cpp',td/'pair',td/'ledger']+[f'sel/{tag}.txt' for tag in ['pair','ledger','vote','slope']]
 save('sel/등록.json',dict(when=time.time(),rules=a,files={str(k):sha(k) for k in files}))
def get(t,i):
 file=path(t,i);m=read(file.with_suffix('.json'));assert m['proof']==sha(file)
 return np.fromfile(file,'u1').reshape(len(groups[i]),150,-1),m
def runone(t,i):
 now=time.time()
 plan=read('sel/등록.json')
 for key,v in plan['files'].items():assert sha(key)==v
 x=load(t,i);r=source(i)[1];n=len(r);v=x['options']['v'];ref=r['v']
 target=ref[:,:,7:9].mean((0,1)).max(0)
 def apply(exe,m,extra=None):
    k={'pair':283,'ledger':15,'vote':len(vote()),'slope':len(slope())}[exe]
    q=np.concatenate([ref[:,:,:m],v],2)
    buf=np.asarray([n,q.shape[2]],'i4').tobytes()
    if extra is not None:
        z=np.empty((n,150),dtype=[('v','i4',(q.shape[2],2)),('ix','u1',298)])
        z['v']=q;z['ix']=extra
        buf+=z.tobytes()
    else:buf+=q.tobytes()
    dst=Path(f'sel/{t}{i}.{exe}')
    lib={'pair':td,'ledger':td,'vote':hzdir,'slope':root}[exe]
    subprocess.run([str(lib/exe),f'sel/{exe}.txt',str(dst)],input=buf,check=True)
    return np.fromfile(dst,'u1').reshape(n,150,k)
 oldix=np.concatenate([apply('pair',5),apply('ledger',5)],axis=2)+2
 ix=np.concatenate([oldix,apply('vote',7,oldix),apply('slope',9)],axis=2)
 assert ix.min()>=7 and ix.max()<103 and ix.shape[-1]==len(plan['rules'])
 file=path(t,i)
 with file.open('xb') as fp:ix.tofile(fp)
 memo={};metrics={};idx=np.arange(n)[:,None],np.arange(150)[None,:];aliases=[]
 for j,(rule,*_) in enumerate(plan['rules']):
    sig=hashlib.sha256(ix[:,:,j].tobytes()).digest()
    if sig not in memo:
        y=v[(*idx,ix[:,:,j]-7)]
        avg=y.mean((0,1));period=y.reshape(n,3,50,2).mean((0,2))*100/N
        step=np.diff(period,axis=0);d=np.diff(y,axis=1)
        k=t+'-'+rule;memo[sig]=k
        metrics[k]=dict(col=j,avg=avg*100/N,delta=(avg-target)*100/N,period=period,both=bool(step.min()>0),worst=step.min(),rise=(d.min(-1)>0).sum(),fall=(d.max(-1)<0).sum())
    aliases.append(memo[sig])
 max3=v.max(2).reshape(n,3,50,2).mean((0,2))*100/N
 save(file.with_suffix('.json'),dict(time=time.time(),sd=np.sqrt(x['basis']['second'].mean()/N-mu**2),proof=sha(file),metrics=metrics,aliases=aliases,ceil=max3))
 print(t,i,len(metrics),sum(v['both'] for v in metrics.values()),max(min(v['delta']) for v in metrics.values()),round(time.time()-now,1),int(time.time()),flush=True)
if __name__=='__main__':
 register()
 for t in arms:
    for i in (0,1):
        while not Path(f'runs/{t}/part{i}.json').exists():
            if Path('원본완료.json').exists() and t not in read('원본완료.json')['tags']:sys.exit(0)
            if time.time()>end-163:raise TimeoutError(t)
            time.sleep(1)
        runone(t,i)
