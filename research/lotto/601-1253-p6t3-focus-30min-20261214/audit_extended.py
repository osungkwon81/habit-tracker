from deliver import *
def verify_all():
    seedpanels=[*PRIMARY,*EXTRA]
    audit=json.loads((HERE/'extended-build.json').read_text())
    assert digest(WORK/'extra-raw')==audit['program'] and digest(WORK/'extended-raw.cpp')==audit['src']
    assert digest(HERE/'extend_raw.py')==audit['driver']
    verify=[]
    for tag in seedpanels:
        p=EXT[tag][0]
        for pp in range(p,p+4):
            path=WORK/f'{tag}-{pp}.ext'
            t=time.monotonic()
            while not path.exists() or path.stat().st_size!=253*3*96008:
                if time.monotonic()-t>290:raise TimeoutError(str(path))
                time.sleep(2)
            x=np.memmap(path,mode='r',dtype=[('g','<u8',12000),('var','<f8')],shape=(253,3))
            assert np.all(np.diff(np.sort(x['g']),axis=-1)>0)
            r=np.arange(1001,1254);numbers=DRAWS[r-1,1:].astype('u8')
            hits=np.zeros(x['g'].shape,dtype='u1')
            for j in range(6):hits+=((x['g']>>(numbers[:,j,None,None]-1))&1).astype('u1')
            bonus=(x['g']>>(numbers[:,6,None,None]-1))&1
            grade=np.stack([(hits==3).sum(-1),(hits==4).sum(-1),((hits==5)&(bonus==0)).sum(-1),((hits==5)&(bonus==1)).sum(-1),(hits==6).sum(-1)],-1)
            verify.append((pp,digest(path),grade,x['var'].copy()))
        print(tag,'independent grade confirmed',time.strftime('%H:%M:%S'),flush=True)
    target=HERE/'extended-var.npz'
    t=time.monotonic()
    while not target.exists() or not zipfile.is_zipfile(target):
        if time.monotonic()-t>50:raise TimeoutError('extended')
        time.sleep(1)
    v=np.load(target)
    for name,arr in zip(('p','proof','raw','var'),zip(*verify)):assert np.array_equal(np.stack(arr),v[name])
    x=load_group(PRIMARY,True,[5,11,15])
    mat=np.concatenate([x['refraw'][:,None],x['base'].sum(-1)[:,None],x['rawall'],v['raw'][:24].sum(-1).reshape(-1,3)],axis=1).reshape(24,253,8).astype(float)
    ids=['현행','P6','G1','G2','G3','G4','G5','G6']
    out=[['원본','기준','지표','차이','95하한','95상한','보정하한','보정상한']]
    rng=np.random.default_rng(202612149)
    moments=np.concatenate([mat.mean(0),(mat**2).mean(0)],axis=1)
    values=np.empty((400000,16))
    for i in range(0,len(values),1000):
        ii=rng.integers(0,253,(1000,253))+np.arange(1000)[:,None]*253
        w=np.bincount(ii.ravel(),minlength=253000).reshape(1000,253)
        values[i:i+1000]=w@moments/253
    sds=np.sqrt((values[:,8:]-values[:,:8]**2)*(6072/6071))
    for i in range(2,len(ids)):
        for j in ([0,1] if i<5 else [0,1,4]):
            for k,b,data in [('평균',values[:,:8],mat.mean((0,1))),('표준편차',sds,mat.std((0,1),ddof=1))]:
                ci=np.quantile(b[:,i]-b[:,j],[.025,.975,.025/30,1-.025/30])
                out.append([ids[i],ids[j],k,*np.round([data[i]-data[j],*ci],6)])
    rows_csv('원본편차구간',out)
    for row in out:
        if row[0]=='G6':print(row)
if __name__=='__main__':verify_all()
