from kernel import *
import copy
def membership(k):
    p=Path(f'cache/p{k}.npz')
    assert sha(p)==read(p.with_suffix('.json'))['archive']
    with np.load(p) as z:menu=z['menu']
    n=len(menu);occupied=np.zeros_like(menu,dtype=bool)
    folder0=folder(k)
    for i in range(n):
        fn=folder0/f'{ws.seeds[i]}.bin'
        digest(k,ws.seeds[i])
        data=np.fromfile(fn,o.dataTypeFor(244))
        a=np.sort(data['options']['g'].reshape(150,-1),1)
        for j,(x,y) in enumerate(zip(a,menu[i])):
            idx=np.searchsorted(x,y)
            occupied[i,j]=x[np.minimum(idx,len(x)-1)]==y
            assert (~occupied[i,j]).sum()>=24
    target=Path(f'cache/member{k}.npz')
    with target.open('xb') as f:np.savez_compressed(f,listed=occupied)
    save(target.with_suffix('.json'),dict(when=time.time(),file=sha(target),origin=sha(p),source=sha('unlisted.py'),prefix=eng.fingerprint(occupied[:71,:100])))
    print(k,stamp(),flush=True)
def bitmap(b):
    f=Path(f'cache/member{b.k}.npz')
    rec=read(f.with_suffix('.json'))
    assert rec['file']==sha(f) and rec['source']==sha('unlisted.py')
    with np.load(f) as z:v=z['listed'][:b.n,:b.length]
    assert eng.fingerprint(v[:71,:100])==rec['prefix']
    return v
def revised(b):
    c=copy.copy(b)
    used=bitmap(b)
    # First keep the ranked unlisted games, then fill empty slots with the unlisted remainder.
    spare=b.menu.reshape(*b.shape,-1)
    mask=used.reshape(*b.shape,-1)
    valid=~mask
    assert valid.sum(2).min()>=24
    row=np.cumsum(valid,axis=2)
    stock=np.empty((*b.shape,24),'u8')
    stock[:]=spare[valid&(row<=24)].reshape(*b.shape,24)
    c.menu=np.empty_like(b.menu)
    for idx in range(32):
        rank=used[:,:,idx].argsort(axis=2,kind='stable')
        existing=np.take_along_axis(b.menu[:,:,idx],rank,axis=2)
        count=(~used[:,:,idx]).sum(2)
        extra=np.arange(24)[None,None,:]-count[:,:,None]
        c.menu[:,:,idx]=np.where(extra<0,existing,np.take_along_axis(stock,(extra+idx)%24,axis=2))
    return c
if __name__=='__main__':
    for k in trials+reserved:membership(k)
