from source_pool import *
def dtype(k):
    return np.dtype([('hash','<u8',2),('count','<i4'),('kept','<i4'),('items',typ,k)])
def run(tag,exe,kind,width,workers=2):
    path=Path('runs')/tag
    path.mkdir()
    old=Path('../1105-1254-lab1-l7273-20261218')
    files=['bank.hpp','raw','raw.cpp','source_pool.py','batch_pool.py',exe,exe+'.cpp',cov/'common.hpp',cov/'pool.hpp',cov/'exact.hpp',orig/'hybrid.cpp',old/'domain.hpp',old/'increment.hpp',cov/'draws.tsv','등록.json']
    save(path/'plan.json',dict(tag=tag,program=exe,id=kind,width=width,time=time.time(),source={str(f):sha(f) for f in files}))
    def one(p):
        t=time.time()
        target=path/f'{p}.bin'
        cards=subprocess.check_output(['./'+exe,str(p),str(kind),str(width),str(target)])
        assert len(cards)==14400000
        evidence=subprocess.check_output(['./raw',str(width),str(target),str(p)],input=cards)
        assert len(evidence)==150*12*4
        check=path/f'{p}.raw'
        with check.open('xb') as f:f.write(evidence)
        z=np.fromfile(target,dtype(width))
        assert len(z)==150 and (z['count']==12000).all()
        assert (z['items']['v']>0).all() and (z['items']['v']<N).all()
        save(path/f'{p}.json',dict(sha=sha(target),scores=sha(check),pool=hashlib.sha256(cards).hexdigest(),elapsed=time.time()-t))
        if p%10==1 or p in [3010,2102]:print(tag,p,round(time.time()-t,3),int(time.time()),flush=True)
    for part,seq in zip(['main','extra'],groups):
        z=original(part)
        with ThreadPoolExecutor(max_workers=workers) as w:list(w.map(one,seq))
        save(path/(part+'.json'),dict(time=time.time(),seq=seq))
        print(tag,part,'ok',time.time(),flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:
        tag,exe,kind,width,workers=s.split('/')
        run(tag,exe,int(kind),int(width),int(workers))
