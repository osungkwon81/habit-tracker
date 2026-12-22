from kernel import *
def refine(b,entries):
    config=[r[:8] for r in entries]
    unique=list(dict.fromkeys(tuple(x) for x in config))
    initial=combo(b,unique)
    grab=[unique.index(tuple(r)) for r in config]
    n=len(entries)
    x=np.empty(b.shape,np.dtype([('parents','u8',(2,10)),('fixed','u8',20),('menu','u8',(32,24)),('g','u8',(n,10))]))
    x['parents']=b.base[:,:,1:3];x['fixed']=b.fixed;x['menu']=b.menu;x['g']=initial[:,:,grab]
    params=np.array([r[8:] for r in entries],dtype='i4')
    assert params.shape==(n,4)
    z=subprocess.check_output([str(here/'refine')],input=np.array([n],'i4').tobytes()+params.tobytes()+x.tobytes())
    return np.frombuffer(z,'u8').reshape(*b.shape,n,10)
def build(b,d,which):
    ix=needed(d,which)
    v=refine(b,[d['hands'][i] for i in ix])
    a=[None]*len(d['hands'])
    for j,i in enumerate(ix):a[i]=v[:,:,j]
    return a,{}
