from panels import *
def inputs(p):
    return np.fromfile(f'fit/{p}.bin',dtype=[('tickets','<u8',(10,)),('a','<i4'),('j','<i4')]).reshape(150,2)
def process(p):
    assert not Path(f'fit/{p}.bin').exists()
    subprocess.run(['./fit-banks',str(p)],check=True)
    g=inputs(p)
    y=np.concatenate([selections(p)[:,:2],g['tickets']],axis=1)
    assert (np.bitwise_count(y)==6).all() and (y<(1<<45)).all()
    for j in (2,3):
        v=np.concatenate([y[:,0],y[:,1],y[:,j]],axis=1)
        assert (np.diff(np.sort(v,axis=1),axis=1)>0).all()
    assert (np.diff(g['a'][:,0])>=0).all() and (g['a'][:,1]==1875065).all()
    path=Path(f'scratch/fit-{p}.tmp')
    raw=np.memmap(path,mode='r',dtype='<u8',shape=(150,2,12000))
    assert ((raw.reshape(150,2,1200,10)==g['tickets'][:,:,None]).all(-1).any(-1)).all()
    v=np.bitwise_count(raw&truth[1104:,None,None])
    counts=np.stack([(v==k).sum(-1,dtype='i4') for k in range(3,7)],axis=2)
    grade=rate(g['tickets'],truth[1104:],bonus[1104:])
    assert (counts[...,3]>=grade[...,4]).all()
    del raw
    with Path(f'fit/{p}.npz').open('xb') as f:np.savez_compressed(f,raw=counts,grades=grade,sha=sha(path))
    path.unlink()
    print(p,time.time(),flush=True)
if __name__=='__main__':
    for p in range(2101,2197):
        while not Path(f'aggregate/{p}.json').exists() and time.time()<int(sys.argv[1]):
            if Path('completed.json').exists():break
            time.sleep(3)
        if not Path(f'aggregate/{p}.json').exists() or time.time()>=int(sys.argv[1]):break
        process(p)
