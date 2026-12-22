from record import *
header=np.dtype([('hash','<u8',2),('second','<i8'),('usage','<i8'),('qty','i4'),('keep','i4')])
mu=12000*194130/N
def dataType(n):return np.dtype([('basis',header),('options',typ,n)])
def run(tag,n,exe,kind,workers=2):
    folder=Path('runs')/tag
    folder.mkdir()
    first=time.time()
    previous=read(pool/'결과/원본편차점검.json') if tag=='ref' else {}
    files=['등록.json','jobs.py','study.hpp',exe,exe+'.cpp',pool/'bank.hpp',cov/'common.hpp',cov/'pool.hpp',here.parent/'1105-1254-lab1-l7273-20261218/domain.hpp',here.parent/'1105-1254-lab1-l7273-20261218/increment.hpp']
    if tag!='ref':files+=[f for f in sorted(Path('.').glob('*.hpp')) if f.name!='study.hpp']
    save(folder/'plan.json',dict(w=n,tag=tag,kind=kind,start=first,program=exe,proof={str(f):sha(f) for f in files}))
    def job(p):
        f=folder/f'{p}.bin'
        cmd=['./'+exe,str(p),str(f)]+([] if tag=='ref' else [str(kind),str(n)])
        t=time.time()
        buf=subprocess.check_output(cmd)
        raw=np.frombuffer(buf,'<u8').reshape(150,-1,12000)
        assert raw.shape[1]==(3 if tag=='ref' else 1)
        h=[hashlib.sha256(raw[:,k].tobytes()).hexdigest() for k in range(raw.shape[1])]
        if tag=='ref':
            assert h[1]==read(pool/f'runs/X/{p}.json')['pool'],p
            assert h[2]==previous['main' if p<3000 else 'extra']['sha'][str(p)]
            v=np.fromfile(f,header).reshape(150,3)
        else:
            z=np.fromfile(f,dataType(n));assert len(z)==150 and (z['options']['v']>0).all()
            v=z['basis']
        assert (v['qty']==12000).all() and (v['second']/N>mu**2).all() and (v['usage']>=0).all()
        # Score in a separate process, without returning the results to the selection step.
        scores=subprocess.check_output(['./tally'],input=buf)
        assert len(scores)==150*raw.shape[1]*20
        with f.with_suffix('.raw').open('xb') as g:g.write(scores)
        save(f.with_suffix('.json'),dict(records=sha(f),pool=h,scores=sha(f.with_suffix('.raw')),seconds=time.time()-t))
        if p%10==1 or p in [2102,3010]:print(tag,p,round(time.time()-t,2),int(time.time()),flush=True)
    for name,seq in zip(['main','extra'],groups):
        with ThreadPoolExecutor(max_workers=workers) as w:list(w.map(job,seq))
        save(folder/(name+'.json'),dict(seq=seq,time=time.time()))
        print(tag,name,round(time.time()-first,2),int(time.time()),flush=True)
def load(tag,i):
    folder=Path('runs')/tag
    meta=read(folder/'plan.json')
    seq=read(folder/(['main','extra'][i]+'.json'))['seq'];assert seq==groups[i]
    z=[]
    for p in seq:
        f=folder/f'{p}.bin';assert sha(f)==read(f.with_suffix('.json'))['records']
        z.append(np.fromfile(f,header).reshape(150,3) if tag=='ref' else np.fromfile(f,dataType(meta['w'])))
    return np.stack(z)
if __name__=='__main__':
    run('ref',0,'before',0,2)
