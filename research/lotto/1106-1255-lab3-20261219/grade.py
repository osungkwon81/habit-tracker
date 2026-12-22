from baseutil import *
def truth(first,n=150):
    v=np.loadtxt('draws.tsv',dtype='i4')[first-1:first-1+n]
    assert np.array_equal(v[:,0],np.arange(first,first+n))
    m=np.uint64(1)<<(v[:,1:].astype('u8')-1)
    return m[:,:6].sum(1,dtype='u8'),m[:,6]
def score(g,first,validate=True):
    assert g.ndim==3 and g.shape[2]==10 and g.dtype==np.uint64
    if validate:
        assert (np.bitwise_count(g)==6).all() and g.max()<(1<<45)
        assert (np.diff(np.sort(g,axis=2),axis=2)>0).all()
    w,b=truth(first,len(g))
    n=np.bitwise_count(g&w[:,None,None]);extra=(g&b[:,None,None])>0
    z=np.empty(g.shape,dtype='u1')
    for k,c in enumerate([n==3,n==4,(n==5)&~extra,(n==5)&extra,n==6]):z[:,:,k]=c.sum(2)
    z[:,:,5]=np.bitwise_count(np.bitwise_or.reduce(g,axis=2))
    z[:,:,6:8]=0
    for i in range(1,10):
        overlap=np.bitwise_count(g[:,:,i,None]&g[:,:,:i])
        z[:,:,6]+=overlap.sum(2,dtype='u1')
        z[:,:,7]=np.maximum(z[:,:,7],overlap.max(2))
    z[:,:,8]=n.sum(2);z[:,:,9]=n.max(2)
    assert np.array_equal((z[:,:,:5].sum(2)>0),z[:,:,9]>=3)
    return z
def deck(tag,p,first,verify=False):
    loc=out/tag/str(p)
    g=np.fromfile(str(loc)+'.decks','<u8').reshape(150,len(getcodes(tag)),10)
    z=score(g,first)
    file=Path(str(loc)+'.scores')
    if verify:
        assert np.array_equal(z,np.fromfile(file,'u1').reshape(z.shape)),(tag,p)
    else:
        with file.open('xb') as f:z.tofile(f)
    return z
def load_scores(tag,seed):
    return np.stack([np.fromfile(out/tag/f'{p}.scores','u1').reshape(150,len(getcodes(tag)),10) for p in seed])
