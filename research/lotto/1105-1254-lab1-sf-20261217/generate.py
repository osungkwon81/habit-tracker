from prepare import *
newtype=dtype(12,16)
def new(p):return np.fromfile(f'runs/{p}.dat',newtype)
def run(p):
    t=time.time()
    if p!=2101:subprocess.run(['./fusion',str(p)],check=True)
    a=get(p);f=new(p)
    assert len(a)==len(f)==150
    z=np.concatenate([a['games'][:,1:],f['games']],axis=1)
    assert ((np.bitwise_count(z)==6)&(z<(1<<45))).all()
    assert np.all(np.diff(np.sort(z,axis=2),axis=2)>0)
    assert not (z[:,:,:,None]==a['anchor'][:,None,None]).any()
    assert (np.bitwise_count(z[:,:,:,None]&a['anchor'][:,None,None])<=2).all()
    assert (f['wins']>0).all() and (f['wins'][:,:,0]<=1941300).all()
    raw=Path(f'scratch/{p}.tmp')
    m=np.memmap(raw,'<u8','r',shape=(150,12000))
    assert m.nbytes==raw.stat().st_size and (np.bitwise_count(m)==6).all() and m.max()<1<<45
    for i in range(150):
        v=np.sort(m[i]);assert (np.diff(v)>0).all()
        assert not np.isin(a['anchor'][i],v).any()
        assert np.array_equal(v[np.searchsorted(v,z[i])],z[i])
    del m
    save(f'runs/{p}.json',dict(source=sha(f'runs/{p}.in'),output=sha(f'runs/{p}.dat'),bank=sha(raw),time=time.time()))
    raw.unlink()
    print(p,round(time.time()-t,2),int(time.time()),flush=True)
if __name__=='__main__':
    paths=['설계.md','prepare.py','generate.py','fusion.cpp','fusion','main_inputs.json','extra_inputs.json',cov/'draws.tsv',orig/'hybrid.cpp',orig/'scratch/search.inc',orig/'scratch/relabel.inc',cov/'pool.hpp',cov/'common.hpp',cov/'exact.hpp']
    save('manifest.json',dict(start=1797514887,deadline=1797515487,files={str(x):sha(x) for x in paths}))
    run(2101)
    seq=groups[0][1:]+groups[1]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for j in range(0,len(seq),2):list(pool.map(run,seq[j:j+2]))
