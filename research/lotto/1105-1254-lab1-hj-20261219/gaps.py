from kernel import *
from math import comb
import copy
def common(n,m):
    return np.array([sum(comb(t,a)*comb(6-t,b)*comb(6-t,d)*comb(33+t,6-a-b-d)
        for a in range(t+1) for b in range(7-t) for d in range(7-t)
        if a+b>=n and a+d>=m and a+b+d<=6) for t in range(7)],dtype='i4')
tables=[common(n,m) for n,m in [(3,3),(4,3),(4,4)]]
def arrange(bank,parents,salt):
    cards=bank.reshape(len(bank),-1)
    bynum=np.argsort(cards,axis=1)
    flat=np.take_along_axis(cards,bynum,1)
    unique=np.ones(flat.shape,bool)
    unique[:,1:]=flat[:,1:]!=flat[:,:-1]
    assert unique.sum(1).min()>=24
    v=parents.reshape(len(bank),20)
    base=np.sort(v,axis=1)
    valid=np.ones(base.shape,bool);valid[:,1:]=base[:,1:]!=base[:,:-1]
    overlap=np.bitwise_count(flat[:,:,None]&base[:,None,:])
    assert overlap.max()<6
    # Subtracting pairwise intersections with distinct H/J tickets gives a lower bound, not their exact union.
    lo=[]
    for lut in tables:
        cost=(lut[overlap]*valid[:,None,:]).sum(2,dtype='i4')
        lo.append(np.maximum(0,int(lut[-1])-cost))
    a,b,c=lo
    a=a.astype('i8')*11350;b=b.astype('i8')*194130;c=c.astype('i8')*194130
    priorities=[a,b,c,np.minimum(a,b),2*a+b,a+2*b,b+3*c,2*a+c]
    noise=flat^salt[:,None]
    noise=(noise^(noise>>30))*np.uint64(0xbf58476d1ce4e5b9)
    noise=(noise^(noise>>27))*np.uint64(0x94d049bb133111eb)
    tie=((noise^(noise>>31))&0xffff).astype('i8')
    pos=[]
    for z in priorities:
        key=np.where(unique,z*65536+tie,-1)
        subset=np.argpartition(key,-24,axis=1)[:,-24:]
        order=np.argsort(-np.take_along_axis(key,subset,axis=1),axis=1,kind='stable')
        ranked=np.take_along_axis(subset,order,axis=1)
        assert np.take_along_axis(key,ranked,axis=1).min()>=0
        pos.append(np.take_along_axis(bynum,ranked,axis=1))
    return np.stack(pos,1).astype('u2')
def create_gaps(k):
    known=read(f'cache/p{k}.json')
    assert known['archive']==sha(f'cache/p{k}.npz')
    with np.load(f'cache/p{k}.npz') as f:
        x=f['menu'];m=f['base'][:,:,1:3];salt=f['noise']
    data=np.stack([arrange(a,b,s) for a,b,s in zip(x,m,salt)])
    cards=np.take_along_axis(x.reshape(*x.shape[:2],1,-1),data.astype('i4'),axis=3)
    assert (np.diff(np.sort(cards,axis=3),axis=3)>0).all()
    p=Path(f'cache/gap{k}.npz')
    with p.open('xb') as fh:np.savez_compressed(fh,ix=data)
    save(p.with_suffix('.json'),dict(stamp=stamp(),k=k,source=sha('gaps.py'),archive=sha(p),pool=known['archive'],formula=[q.tolist() for q in tables],prefix=eng.fingerprint(cards[:71,:100])))
    print('gap',k,stamp(),flush=True)
def reorder(b):
    c=copy.copy(b);p=Path(f'cache/gap{b.k}.npz')
    rec=read(p.with_suffix('.json'))
    assert rec['archive']==sha(p) and rec['source']==sha('gaps.py')
    assert rec['pool']==read(f'cache/p{b.k}.json')['archive']
    with np.load(p) as f:idx=f['ix'][:b.n,:b.length].astype('i4')
    extra=np.take_along_axis(b.menu.reshape(*b.shape,1,-1),idx,axis=3)
    assert eng.fingerprint(extra[:71,:100])==rec['prefix']
    c.menu=b.menu.copy();c.menu[:,:,24:]=extra
    return c
if __name__=='__main__':
    for v in sys.argv[1:]:create_gaps(int(v))
