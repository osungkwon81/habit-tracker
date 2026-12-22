from finalists import *
def replay(t,k):
    folder=Path('runs')/t;cfg=read(folder/'plan.json');record=read(folder/f'{k}.json')
    dst=Path('runs/replay')/f'{t}-{k}.repeat'
    assert sha(cfg['exe'])==cfg['files'][cfg['exe']]
    raw=subprocess.check_output([str(root/cfg['exe']),str(k),str(root/dst),str(cfg['num']),str(cfg['width'])],cwd=prev)
    assert hashlib.sha256(raw).hexdigest()==record['pool'] and sha(dst)==record['records']
    z=np.fromfile(dst,dataType(cfg['width']));basis=z['basis']
    games=np.frombuffer(raw,'u8').reshape(150,12000)
    scores=np.fromfile(folder/f'{k}.raw','i4').reshape(150,5)
    tr=old.truth()
    hits=np.bitwise_count(games&tr[:,0,None]);bonus=(games&tr[:,1,None])!=0
    assert np.array_equal(scores,np.stack([y.sum(-1) for y in [hits==3,hits==4,(hits==5)&~bonus,(hits==5)&bonus,hits==6]],axis=1))
    for j,v in enumerate(games):assert np.isin(z['options']['g'][j],v).all()
    b=subprocess.check_output([str(prev/'distribution')],input=np.int32(150).tobytes()+raw)
    counts=np.frombuffer(b,'i4').reshape(150,12001);span=np.arange(12001,dtype='i8')
    assert np.all(counts.sum(1)==N) and np.all(counts@span==12000*194130)
    assert np.array_equal(counts@(span*span),basis['second'])
    r=[]
    for j,row in enumerate(counts):
        occupied=np.flatnonzero(row);qt=np.searchsorted(np.cumsum(row),N*np.array([.01,.05,.5,.95,.99]))
        r.append([t,k,1105+j,mu,math.sqrt(basis['second'][j]/N-mu*mu),occupied.min(),*qt,occupied.max(),int(row[400:].sum())])
    print(t,k,min(y[5] for y in r),max(y[-2] for y in r),sum(y[-1] for y in r),int(time.time()),flush=True)
    return r
if __name__=='__main__':
    p=freezeplan();(Path('runs')/'replay').mkdir()
    tags=list(dict.fromkeys([origin(p['goals'][j][0]) for j in ['main','trend','safest']]+['D','H','U']))
    tags=tags[:4]
    r=[]
    for t in tags:
        for k in [2101,3001]:r+=replay(t,k)
    table('원본전수분포',['원본 시드 회차 이론평균 이론표준편차 최소 하위1% 하위5% 중앙값 상위5% 상위1% 최대 400개이상인결과수'.split()]+r)
    save(out/'원본검산.json',dict(when=time.time(),checked=len(r),tags=tags,seeds=[2101,3001],total=N*len(r),file=sha(out/'원본전수분포.csv'),checker=sha(prev/'distribution'),source=sha(prev/'distribution.cpp')))
