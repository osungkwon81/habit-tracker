from guard_run import *
from generate import build
def newcase(tag):
    p,a,b,_=EXT[tag]
    base=np.load(HERE/f'ref{p}.npz');rr=base['rounds']
    assert np.array_equal(rr,np.tile(np.arange(a,b+1),4))
    assert np.array_equal(results(base['games'],rr),base['grades'])
    n=len(rr)
    raw=np.empty((n,6,5),'u2');st=np.empty((n,6,6,5),'u2')
    f=np.empty((n,6,6,7),'i4');v=np.empty((n,6),'f8');g=np.empty((*f.shape,10),'u8');proof={}
    for pp,path,x in grouped(p,a,b,tag):
        proof[pp]=digest(path)
        j=(pp-p)*253;s=slice(j,j+253)
        assert np.array_equal(base['seed'][s],[seed_for(pp,r) for r in range(a,b+1)])
        d=x['deck'];o=x['options'];f[s]=o['area'];v[s]=x['variance']
        assert (np.bitwise_count(d)==6).all() and (d<1<<45).all()
        raw[s]=num(results(d,rr[s]))
        ix=o['blocks'];picks=o['picks']
        assert (np.diff(np.sort(ix),axis=-1)>0).all() and (ix<1200).all()
        assert (np.diff(np.sort(picks),axis=-1)>0).all() and (picks<260).all()
        subset=d.reshape(-1,6,1200,10)[np.arange(253)[:,None,None,None],np.arange(6)[None,:,None,None],ix].reshape(-1,6,6,260)
        st[s]=num(results(subset,rr[s]))
        g[s]=np.take_along_axis(subset[:,:,:,None,:],picks,axis=-1)
    assert np.all((v[:,0]>=v[:,2])&(v[:,2]>=v[:,3])&(v[:,4]>=v[:,5]))
    grades=results(g,rr)
    assert np.all(num(grades)<=st[:,:,:,None,:]) and (st<=raw[:,:,None,:]).all()
    assert (f[:,:,:,3:6]==AREAK).all()
    with (HERE/(tag+'-inputs.json')).open('x') as h:json.dump(proof,h,indent=1)
    save(tag,raw=raw,sub=st,games=g,grades=grades,fair=f,rounds=rr,var=v)
    print('new cases',tag,len(rr),time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    for tag in sys.argv[2:]:
        p=EXT[tag][0]
        assert (HERE/f'ref{p}.npz').exists()
        build(tag,2);newcase(tag)
