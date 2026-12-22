from extra import *
fmt=np.dtype([('sub','<u2',5),('final','<u2',10),('grade','u1',10)])
def verify_part(t,p,limited=False):
    q=work(t,p);_,a,b,_=EXT[t]
    f=HERE/(f'check-{p}.npz' if limited else f'score-{t}-{p}.npz')
    tick=time.monotonic()
    while not f.exists() or not zipfile.is_zipfile(f):
        if time.monotonic()-tick>1800:raise TimeoutError(str(f))
        time.sleep(2)
    v=np.load(f);n=v['grades'].shape[1]
    result=subprocess.run([WORK/'recount',WORK/'draws.tsv',q.with_suffix('.bank'),q.with_suffix('.limited' if limited else '.idx'),str(a),str(b),str(n)],stdout=subprocess.PIPE,check=True)
    x=np.frombuffer(result.stdout,fmt).reshape(-1,n)
    assert np.array_equal(x['sub'],v['counts']) and np.array_equal(x['grade'],v['grades'])
    if limited:
        d=np.memmap(q.with_suffix('.bank'),'<u8',mode='r').reshape(-1,12000)
        assert np.array_equal(d[np.arange(len(x))[:,None,None],x['final']],v['games'])
    else:
        assert np.array_equal(x['final'],v['ids'])
    return [f.name,digest(f),x.size]
if __name__=='__main__':
    proof=compile_cpp((HERE/'check.cpp').read_text(),'recount')
    rec=[]
    for t in TAGS+NEW:
        for _,p in pairs([t]):rec.append(verify_part(t,p,t in NEW))
        print(t,'verified',sum(r[-1] for r in rec),now(),flush=True)
        if t=='early':put('core-check.json',dict(build=proof,summary=rec))
    put('check-report.json',dict(build=proof,summary=rec,when=now()))
