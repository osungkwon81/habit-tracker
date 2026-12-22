from extra_plan import *
def rules():
    families=[('P',3),('W',1),('D',4),('T',5)]
    ratios=[10,15,20,23,25,27,29,30,32,35,40,60]
    choices=[0,70,250,650,1600,4200,1000000]
    return [(f'{f}{m:02d}-{w:02d}-{j}',v,w,m,q) for f,v in families for m in range(12) for w in ratios for j,q in enumerate(choices) if (m==0)==(j==0)]
def file(t,i):return str(ext/'policy'/f'{t}{i}')
def readset(t,i):
    f=file(t,i);q=read(f+'.json')
    for name,h in q['files'].items():assert sha(name)==h
    a=np.fromfile(f+'.sel',dtype='u1').reshape(len(groups[i]),150,-1)
    assert a.min()>=8 and a.shape[2]==len(q['rows'])
    return a-8,q
def evaluate(t,i):
    n=len(groups[i]);ref=initial(i);a=load(t,i);z=a['options']['v']
    sd=np.sqrt(a['basis']['second'].mean()/N-mu**2)
    reg=read(ext/'규칙등록.json')
    for f,h in reg['files'].items():assert sha(f)==h
    f=file(t,i);items=rules()
    v=np.concatenate([ref['v'],z],axis=2)
    subprocess.run(['./path_rules',str(ext/'path.txt'),f+'.sel'],input=np.array([n,v.shape[2]],'i4').tobytes()+v.tobytes(),check=True)
    a0=np.fromfile(f+'.sel','u1').reshape(n,150,-1)
    assert a0.shape[2]==len(items)
    known={};rows={};idx=np.arange(n)[:,None],np.arange(150)[None,:]
    for j,(nm,guard,w,b,c) in enumerate(items):
        u=a0[:,:,j];sig=hashlib.sha256(u.tobytes()).hexdigest()
        if sig not in known:
            y=v[(*idx,u)]
            assert (y>=v[:,:,guard]).all() and (y>=v[:,:,1]).all()
            cond=y-v[:,:,4];prev=np.diff(y,axis=1)
            periods=y.reshape(n,3,50,2).mean((0,2))*100/N
            growth=np.diff(periods,axis=0)
            known[sig]=dict(mean=y.mean((0,1))*100/N,delta=cond.mean((0,1))*100/N,
                x1=(y>=v[:,:,3]).all(-1).sum(),ncheck=(cond>=0).all(-1).sum(),nboth=(cond>0).all(-1).sum(),
                up=(prev>0).all(-1).sum(),down=(prev<0).all(-1).sum(),short=bool((growth>0).all()),slope=growth.min(),period=periods,seq=sig)
        rows[t+'-'+nm]=known[sig]
    files={str(name):sha(name) for name in [ext/'규칙등록.json',f+'.sel',Path('runs')/t/'plan.json']}
    save(f+'.json',dict(time=time.time(),files=files,dev=sd,rows=rows))
    r=ref['v'][:,:,4];up=(np.diff(r,axis=1)>0).all(-1).sum();down=(np.diff(r,axis=1)<0).all(-1).sum()
    elig=[k for k,l in rows.items() if min(l['delta'])>0 and l['x1']==n*150 and l['up']>up and l['down']<down]
    best=max(elig,key=lambda k:(min(rows[k]['up']-up,down-rows[k]['down']),min(rows[k]['delta']))) if elig else '-'
    print(t,i,len(known),len(elig),sum(int(l['short']) for l in rows.values()),best, ([rows[best]['up'],rows[best]['down'],rows[best]['delta'].round(6)] if best!='-' else ''),int(time.time()),flush=True)
def register():
    pars=rules()
    extended('시간별규칙',[['선발코드','하한위치','합산비중','시간조건','동반개선가점']]+pars)
    with (ext/'path.txt').open('x') as fp:
        for x in pars:print(*x[1:],file=fp)
    files=['연장계획.md','extra_rules.py','path_rules.cpp','path_rules',ext/'입력.json',ext/'path.txt',ext/'시간별규칙.csv','1차검증기록.json']
    save(ext/'규칙등록.json',dict(when=time.time(),count=len(pars),tag=menu,files={str(f):sha(f) for f in files}))
    print(len(pars),time.time(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:
        for t in sys.argv[1]:
            for i,m in enumerate(['main','extra']):
                while not Path(f'runs/{t}/{m}.json').exists():
                    if time.time()>1797599416:raise TimeoutError(t)
                    time.sleep(4)
                evaluate(t,i)
