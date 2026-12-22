from extra import *
def fetch(tag):
    wait_for(tag)
    start=time.time()
    while not (HERE/f'{tag}-extra.npz').exists():
        if time.time()-start>450:raise TimeoutError(tag)
        time.sleep(3)
    d=np.load(HERE/f'{tag}-blend.npz')
    x=np.load(HERE/f'{tag}-extra.npz')
    p,c=prior(tag)
    n=len(d['rounds'])
    idx=np.concatenate([d['picks'],x['picks'],c['idx'][:,[96,0,261]]],axis=1)
    m=p['group'][np.arange(n)[:,None,None],idx]
    cards=np.concatenate([m,p['app'][:,None,:],p['auto'][:,None,:]],axis=1)
    return d,x,p,c,cards
def exact(tag):
    d,x,p,c,m=fetch(tag)
    t=time.time()
    dst=HERE/f'{tag}-fair.npy'
    assert not dst.exists()
    f=WORK/f'{tag}.allgames'
    g=WORK/f'{tag}.counts'
    order=np.sort(m.reshape(-1,10),axis=-1)
    unique,rev=np.unique(order.view('V80').reshape(-1),return_inverse=True)
    with f.open('xb') as out:unique.view('u8').reshape(-1,10).tofile(out)
    subprocess.run([WORK/'count',f,g,'7841','16'],check=True)
    values=np.fromfile(g,dtype='<i4')
    assert len(values)==len(unique)
    best=values[rev].reshape(m.shape[:2])
    for data,start in [(d,0),(x,129)]:
        original=data['cover'];current=best[:,start:start+original.shape[1]]
        assert np.all((original==0)|(current==original))
    assert (best[:,128]>=best[:,:129].max(axis=1)).all()
    assert np.array_equal(best[:,135],c['fair'][:,0])
    assert np.array_equal(best[:,0],c['fair'][:,4])
    assert np.all(np.diff(order,axis=1)>0)
    with dst.open('xb') as out:np.save(out,best)
    print('exact',tag,len(unique),'distinct',round(time.time()-t,1),'s',flush=True)
if __name__=='__main__':
    for tag in sys.argv[2:]:
        if tag=='initial':
            with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(exact,OLD))
        else:exact(tag)
