from td import *
def one(tag,num,exe,workers):
    folder=Path('runs')/tag;folder.mkdir()
    files=['등록.json','td.py','produce.py','mix.hpp',exe,exe+'.cpp',prev/'tally',prev/'tally.cpp',prev/'검증기록.json',*prev.glob('*.hpp'),pool/'bank.hpp',cov/'pool.hpp',cov/'common.hpp']
    t0=time.time()
    save(folder/'plan.json',dict(tag=tag,num=num,exe=exe,width=96,start=t0,files={str(f):sha(f) for f in files}))
    def job(seed):
        f=folder/f'{seed}.bin'
        t=time.time()
        buf=subprocess.check_output([str(root/exe),str(seed),str(root/f),str(num),'96'],cwd=prev)
        assert len(buf)==150*12000*8
        z=np.fromfile(f,dataType(96));assert len(z)==150
        assert (z['basis']['qty']==12000).all() and (z['options']['v']>0).all()
        scores=subprocess.check_output([str(prev/'tally')],input=buf,cwd=prev);assert len(scores)==150*20
        with f.with_suffix('.raw').open('xb') as fp:fp.write(scores)
        save(f.with_suffix('.json'),dict(records=sha(f),pool=hashlib.sha256(buf).hexdigest(),raw=sha(f.with_suffix('.raw')),seconds=time.time()-t))
        if seed%10==1 or seed in (2102,3010):print(tag,seed,round(time.time()-t,2),round(math.sqrt(z['basis']['second'].mean()/N-mu**2),2),int(time.time()),flush=True)
    for i,seq in enumerate(groups):
        with ThreadPoolExecutor(max_workers=workers) as w:list(w.map(job,seq))
        save(folder/f'part{i}.json',dict(seeds=seq,end=time.time()))
        print(tag,i,round(time.time()-t0,1),int(time.time()),flush=True)
def loadset(tag,i):
    if tag=='T':
        with contextlib.chdir(prev):return xy.load('T',i)
    folder=Path('runs')/tag;items=[]
    q=read(folder/'plan.json')
    for f,h in q['files'].items():assert sha(f)==h,f
    assert read(folder/f'part{i}.json')['seeds']==groups[i]
    for x in groups[i]:
        f=folder/f'{x}.bin';assert sha(f)==read(f.with_suffix('.json'))['records']
        items.append(np.fromfile(f,dataType(96)))
    return np.stack(items)
if __name__=='__main__':
    for n,t in enumerate(sys.argv[1]):one(t,int(sys.argv[2])+n,sys.argv[3],int(sys.argv[4]))
