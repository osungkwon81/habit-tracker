from runext import *
from source import freeze
def oldref():
    p=2;a=321;b=600;t=b-a+1
    tag='past'
    with gzip.open(PREV/'build-hashes.json.gz','rt') as f:
        old={(i,r):sha for i,r,sd,ref,sha,digest in json.load(f)}
    n=4*t;data=np.empty(n,RECS);rr=np.tile(np.arange(a,b+1),4)
    app=np.empty((n,10),'u8');auto=np.empty_like(app)
    raw=np.empty(n,'i4');stage=np.empty((n,2),'i4')
    order=np.arange(12000)
    for j,r in enumerate(rr):
        pp=p+j//t
        payload=(WORK/f'{pp}-{r}.bin').read_bytes()
        row=np.frombuffer(payload,POOL)[0]
        assert checked(payload)==old[pp,r]
        assert row['seed']==seed_for(pp,int(r))
        sel=shortlist(order,int(row['seed']))
        feat=row['features'];sub=feat[sel]
        data[j]=(row['seed'],sub['mask'],sub['scores'][:,:4])
        app[j]=row['app'][:10];auto[j]=row['auto']
        x=np.bitwise_count(feat['mask']&WIN[r-1])>=3
        raw[j]=x.sum();stage[j]=[x[:260].sum(),x[sel].sum()]
    for i,v in enumerate(np.split(data,4)):v.tofile(WORK/f'{tag}-{p+i}.in')
    with ThreadPoolExecutor(max_workers=2) as ex:
        rec=np.concatenate(list(ex.map(deep,[(tag,i,a,b) for i in range(p,p+4)])))
    prev=np.load(BLEND/'build-blend.npz')
    assert np.array_equal(prev['picks'].reshape(4,480,-1,10)[:,:t,21].reshape(n,10),rec['ix'][:,0])
    games=np.concatenate([app[:,None],data['balls'][np.arange(n)[:,None,None],rec['ix']],auto[:,None]],1)
    fair=count(games,tag)
    assert np.array_equal(fair[:,1:3],rec['area'])
    save('early-ref',raw=raw,stage=stage,rounds=rr,grades=results(games,rr),games=games,fair=fair)
    print('earlier controls checked',n,time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    wait(90)
    if sys.argv[2]=='source':
        freeze.run([2,3,4,5],321,600)
    oldref()
