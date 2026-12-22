from inspect_results import *
refined_names=['R15','R24','R27','R29','R30','R31','R32','R-Free','R-D','R-Step']
ids=[0,2,3,4,5,6,7]
dt3=np.dtype([('games','<u8',(10,10)),('wins','<i4',(10,2)),('choice','<i4',4),('fp','<u8',2)])
def refined(p):return np.fromfile(f'refined/{p}.dat',dt3)
def evaluate(p,w):
    start=time.time()
    fn=Path(f'refined/{p}.dat');temp=Path(f'scratch/r{p}.tmp')
    assert Path(f'secondary/{p}.json').is_file()
    if p!=2101:subprocess.run(['./relabel',str(p),str(fn),str(temp)],check=True)
    m=refined(p);assert len(m)==150
    g=m['games'];v=m['wins'];x=fixed(p)[:,3:23]
    assert np.all(np.bitwise_count(g)==6) and np.all(g<(1<<45))
    assert (np.diff(np.sort(g,axis=2),axis=-1)>0).all()
    assert (np.bitwise_count(g[:,:7,:,None]&x[:,None,None,:])<3).all()
    assert not (g[:,:,:,None]==x[:,None,None,:]).any()
    a=secondary(p)['wins'][:,ids]
    y=load(p)['wins']
    assert np.array_equal(v[:,:7,0],a[:,:,0]) and (v[:,:7,1]>=a[:,:,1]).all()
    assert (v[:,8]>=y[:,2]).all() and (v[:,7,1]>=y[:,2,1]).all()
    assert (np.diff(v[:,[0,1,2,3,4,5,6,9],0],axis=0)>=0).all()
    gr=grade(g)
    verify_grades(g,gr)
    bank=np.memmap(temp,dtype='<u8',mode='r',shape=(150,12000))
    assert temp.stat().st_size==bank.nbytes and np.all(np.bitwise_count(bank)==6) and bank.max()<(1<<45)
    raw=np.zeros((150,5),'i4')
    for j in range(0,150,10):
        sl=slice(j,j+10);b=bank[sl];sort=np.sort(b,axis=-1)
        assert (np.diff(sort,axis=-1)>0).all()
        for r,pool in enumerate(sort):
            tickets=g[j+r]
            assert np.array_equal(pool[np.searchsorted(pool,tickets)],tickets)
            assert not np.isin(x[j+r],pool).any()
        count=np.bitwise_count(b&truth[sl,None])
        hit=(b&bonus[sl,None])!=0
        raw[sl]=np.stack([v.sum(-1) for v in (count==3,count==4,(count==5)&~hit,(count==5)&hit,count==6)],-1)
    del bank
    assert (raw[:,None]>=gr).all()
    if p in [2101,2136,2171,3001,3010]:
        with np.load(f'runs/{p}.npz') as u:anchors=u['anchor']
        s=StringIO()
        for i in [0,49,50,99,100,149]:
            print(p,1105+i,anchors[i],10,*x[i],file=s)
            for j in range(10):print(*v[i,j],*g[i,j],file=s)
        rows=subprocess.check_output(['./audit'],input=s.getvalue(),text=True).strip().splitlines()
        assert len(rows)==60
        w.writerows([[c,d,refined_names[int(j)],f,u,v] for c,d,j,f,u,v in [r.split(',') for r in rows]])
    with open(f'refined/{p}.npz','xb') as file:np.savez_compressed(file,grade=gr,raw=raw)
    evidence={str(f):sha(f) for f in [fn,temp,f'refined/{p}.npz',f'secondary/{p}.dat',f'runs/{p}.dat']}
    save(f'refined/{p}.json',dict(seed=p,files=evidence,end=time.time()))
    temp.unlink()
    print(p,round(time.time()-start,2),int(time.time()),flush=True)
if __name__=='__main__':
    paths=['relabel.md','relabel.cpp','relabel','hybrid.cpp','refine.py','audit.cpp','audit','inspect_results.py']
    save('refined/inputs.json',dict(start=time.time(),names=refined_names,files={str(k):sha(k) for k in paths}))
    with open('결과/후속확률검산.csv','x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['시드','회차','방식','고정20장','자체10장','합산30장'])
        for p in [*range(2101,2172),*range(3001,3011)]:
            while not Path(f'secondary/{p}.json').exists() and time.time()<1797513570:time.sleep(1)
            evaluate(p,w);f.flush()
