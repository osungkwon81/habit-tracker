from generate import *
dt=dtype(2,0)
def more(p):
    return np.fromfile(f'runs/p{p}.dat',dt)
def run_p(p):
    beg=time.time()
    subprocess.run(['./preserve',str(p)],check=True)
    a=more(p);x,b,ref,m=get(p)
    assert a.shape==(150,)
    w=a['wins'];r=ref['wins'][:,[6,5]]
    assert (w>=r).all() and np.array_equal(w[:,:,0],r[:,:,0])
    assert np.all(np.bitwise_count(a['games'])==6)
    assert (np.bitwise_count(a['games'][:,:,:,None]&x[:,None,None,3:])<3).all()
    print(p,round(time.time()-beg,2),int(time.time()),flush=True)
if __name__=='__main__':
    save('extra_plan.json',{k:sha(k) for k in ['preserve','preserve.cpp','preserve_run.py','보존.md']})
    with ThreadPoolExecutor(max_workers=2) as workers:
        seq=group1+group2
        for i in range(0,len(seq),2):list(workers.map(run_p,seq[i:i+2]))
