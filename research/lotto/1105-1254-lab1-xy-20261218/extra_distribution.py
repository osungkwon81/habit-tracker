from extra_score import *
from extra_check import wait_for_file
def replay(t,seed):
    root=Path('runs')/t;cfg=read(root/'plan.json');proof=read(root/f'{seed}.json')
    dest=Path('proof')/'late'/f'{t}-{seed}.reproduced'
    assert sha(cfg['program'])==cfg['proof'][cfg['program']]
    raw=subprocess.check_output(['./'+cfg['program'],str(seed),str(dest),str(cfg['kind']),str(cfg['w'])])
    assert hashlib.sha256(raw).hexdigest()==proof['pool'][0] and sha(dest)==proof['records']
    basis=np.fromfile(dest,dataType(cfg['w']))['basis']
    result0=subprocess.check_output(['./distribution'],input=np.int32(150).tobytes()+raw)
    a=np.frombuffer(result0,'<i4').reshape(150,12001)
    v=np.arange(12001,dtype='i8')
    assert np.all(a.sum(1)==N) and np.all(a@v==12000*194130)
    assert np.array_equal(a@(v*v),basis['second'])
    rows=[]
    for i,y in enumerate(a):
        values=np.flatnonzero(y)
        p=np.searchsorted(np.cumsum(y),N*np.array([.01,.05,.5,.95,.99]))
        rows.append([t,seed,1105+i,mu,np.sqrt(y@(v*v)/N-mu*mu),values.min(),*p,values.max(),int(y[400:].sum())])
    print(t,seed,min(r[5] for r in rows),max(r[-2] for r in rows),sum(r[-1] for r in rows),time.time(),flush=True)
    return rows
if __name__=='__main__':
    p=waitExt();wait_for_file(Path('proof/RST/0.json'))
    Path('proof/late').mkdir()
    tags=list(dict.fromkeys(['N',p['goals']['main'][0],'T']))
    rows=[]
    for t in tags:
        for seed in [2101,3001]:rows+=replay(t,seed)
    extended('원본전수분포',['원본 시드 회차 이론평균 이론표준편차 최소 하위1% 하위5% 중앙값 상위5% 상위1% 최대 400개이상인결과수'.split()]+rows)
    save(ext/'원본검산.json',dict(checked=len(rows),tags=tags,draws=[1105,1254],seeds=[2101,3001],file=sha(ext/'원본전수분포.csv'),total=len(rows)*N))
