from refine import *
dtype_reset=np.dtype([('m',dt),('s',dt2),('r',dt3)])
def reload_test(p):
    z=np.fromfile(f'ablation/{p}.dat',dtype_reset)
    assert z.shape==(150,)
    return z
def run_reset(p):
    begin=time.time()
    path=f'ablation/{p}.dat'
    if p!=3001:subprocess.run(['./restart',str(p),path],check=True)
    z=reload_test(p)
    t=load(p)
    assert np.array_equal(t['games'][:,[0,2]],z['m']['games'][:,[0,2]])
    assert np.array_equal(t['wins'][:,[0,2]],z['m']['wins'][:,[0,2]])
    assert np.array_equal(t[:1],z['m'][:1]) and np.array_equal(secondary(p)[:1],z['s'][:1])
    g=np.concatenate([z[k]['games'] for k in 'msr'],axis=1)
    v=np.concatenate([z[k]['wins'] for k in 'msr'],axis=1)
    assert (np.bitwise_count(g)==6).all() and (g<(1<<45)).all()
    assert (np.diff(np.sort(g,axis=-1),axis=-1)>0).all()
    x=fixed(p)[:,3:23]
    assert not (g[:,:,:,None]==x[:,None,None,:]).any()
    gr=grade(g);verify_grades(g,gr)
    assert (v>0).all() and (v[:,:,0]<=1941300).all() and (v[:,:,1]<8145060).all()
    save(f'ablation/{p}.json',dict(seed=p,files={path:sha(path)},ended=time.time()))
    print(p,round(time.time()-begin,2),int(time.time()),flush=True)
if __name__=='__main__':
    files=['ablation.md','ablation.cpp','scratch/fit.inc','scratch/search.inc','scratch/relabel.inc','hybrid.cpp','restart','restart_run.py']
    save('ablation/inputs.json',dict(files={s:sha(s) for s in files}))
    for p in range(3001,3011):run_reset(p)
