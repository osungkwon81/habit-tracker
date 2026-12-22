from rules import *
common='TUVWZABCDEFGH'
# 13 physical pools including T, three tailored selection groups
names={'J':'D','K':'G','L':'H'}
alltags=common+''.join(names)
def origin(tag):return names.get(tag,tag)
def listing():
    return [(f'R{g}{k}-{w}-{m}-{c}',g,k,w,m,c) for g in range(4) for k in range(7) for w in [21,25,28,30,32,36,45] for m in [0,75,175,350] for c in [150,450,1100,2400,5500]]
def rulesFor(tag):return listing() if tag in names else rulebook()
def reg():
    table('누적설정',[['ID','하한','유지방식','합산비중','회당목표','가점']]+listing())
    with open('selection/reserve.txt','x') as fp:
        for r in listing():print(*r[1:],file=fp)
    files=['실험계획.md','보완설계.md','ledger.cpp','ledger','reserve.py','selection/reserve.txt',out/'누적설정.csv']
    save('selection/보완.json',dict(tags=alltags,extra=names,when=time.time(),n=len(listing()),files={str(f):sha(f) for f in files}))
def execute(t,i):
    for f,h in read('selection/보완.json')['files'].items():assert sha(f)==h
    v,h=combined(names[t],i)
    n=len(v);q=v['v'];f=sel(t,i);params=listing()
    subprocess.run(['./ledger','selection/reserve.txt',str(f)],input=np.asarray([n,q.shape[2]],dtype='i4').tobytes()+q.tobytes(),check=True)
    ix=np.fromfile(f,'u1').reshape(n,150,len(params));assert ix.min()>=5
    s=np.arange(n)[:,None],np.arange(150)[None,:]
    standard=q[:,:,2:4].mean((0,1)).max(0);lo=q[:,:,2:4].min(2)
    alias=[];known={};rows={}
    for j,(code,g,*_) in enumerate(params):
        digest=hashlib.sha256(ix[:,:,j].tobytes()).hexdigest()
        if digest not in known:
            key=t+'-'+code
            z=q[(*s,ix[:,:,j])]
            if g:assert (z>=[None,q[:,:,1],lo,q[:,:,4]][g]).all()
            period=z.reshape(n,3,50,2).mean((0,2))*100/N
            avg=z.mean((0,1));delta=(avg-standard)*100/N
            a=np.diff(z,axis=1);d=np.diff(period,axis=0)
            known[digest]=key
            rows[key]=dict(j=j,avg=avg*100/N,delta=delta,period=period,both=bool(d.min()>0),minStep=d.min(),
                rise=(a.min(-1)>0).sum(),fall=(a.max(-1)<0).sum(),p=(z>=q[:,:,2]).all(-1).sum(),d=(z>=q[:,:,3]).all(-1).sum(),x=(z>=q[:,:,1]).all(-1).sum(),guard=(z>=lo).all(-1).sum(),seq=digest)
        alias.append(known[digest])
    save(f.with_suffix('.json'),dict(time=time.time(),sd=np.sqrt(h['second'].mean()/N-mu**2),hash=sha(f),unique=rows,alias=alias))
    print(t,i,len(rows),sum(q['both'] for q in rows.values()),max(min(q['delta']) for q in rows.values()),int(time.time()),flush=True)
if __name__=='__main__':
    reg()
    for t in names:
        for i in range(2):
            while not (Path('runs')/names[t]/f'part{i}.json').is_file():
                if time.time()>end-280:raise TimeoutError(t)
                time.sleep(4)
            execute(t,i)
