from metrics10 import *
from collect import DRAWS
from math import comb
from concurrent.futures import ThreadPoolExecutor
from run import OUT
def independently_grade(picks,rounds):
    numbers=DRAWS[rounds-1,1:]
    shape=(len(picks),)+(1,)*(picks.ndim-1)
    m=np.zeros_like(picks,dtype='u1')
    for j in range(6):
        shift=(numbers[:,j].astype('u8')-1).reshape(shape)
        m+=((picks>>shift)&1).astype('u1')
    b=((picks>>(numbers[:,6].astype('u8')-1).reshape(shape))&1)>0
    return np.select([(m==3),(m==4),(m==5)&~b,(m==5)&b,m==6],[5,4,3,2,1],0)
def exhaustive(d,rows,ids):
    masks=selections(d,ids)
    tests=[(i,j) for i in rows for j in range(len(ids))]
    lines=''.join('1001 '+' '.join(map(str,masks[i,j]))+'\n' for i,j in tests)
    r=subprocess.run([WORK/'cover'],input=lines,text=True,check=True,capture_output=True)
    return np.array(r.stdout.split(),dtype='i4').reshape(len(rows),len(ids))
def audit(tag):
    d=load_chunk(tag)
    n=len(d['rounds'])
    st=time.time()
    test=d['idx']
    if tag.startswith('p'):
        add=np.load(HERE/f'{tag}-multi.npz')
        test=np.concatenate([test,add['idx']],axis=1)
        actual=np.concatenate([d['grades'][:,:262],add['grades']],axis=1)
    else:actual=d['grades'][:,:262]
    assert np.all(np.diff(np.sort(test,axis=-1),axis=-1)>0)
    assert np.all(test<260)
    assert np.all((np.bitwise_count(d['group'])==6)&(d['group']<(1<<45)))
    assert np.all(np.diff(np.sort(d['group'],axis=-1),axis=1)>0)
    for i in range(0,n,32):
        chunk=slice(i,i+32)
        choices=d['group'][np.arange(i,min(n,i+32))[:,None,None],test[chunk]]
        rated=independently_grade(choices,d['rounds'][chunk])
        assert np.array_equal(rated,actual[chunk])
    for j,key in enumerate(['app','auto']):
        assert np.array_equal(independently_grade(d[key],d['rounds']),d['grades'][:,262+j])
    assert np.array_equal(independently_grade(d['group'],d['rounds']),d['poolGrade'])
    hashes=json.loads(gzip.decompress((HERE/f'{tag}-hashes.json.gz').read_bytes()))
    assert len(hashes)==n and len(set((p,r) for p,r,_,_,_,_ in hashes))==n
    if tag.startswith('p'):
        ids=[0,121,122,257,258,259,260,262,263]
        key=[1,252]
        samples=list(range(0,n,253))
        samples=[r+key[i%2] for i,r in enumerate(samples)]
        raw=exhaustive(d,samples,ids)
        expected={i:d['fair'][:,j] for j,i in enumerate(coverage_ids)}
        for f in ['exact','leader']:
            p=np.load(HERE/f'{tag}-{f}.npz')
            for j,l in enumerate(p['ids']):expected[int(l)]=p['fair'][:,j]
        assert np.array_equal(raw,np.stack([expected[i][samples] for i in ids],axis=1))
        bonus=d['group'][np.arange(n)[:,None,None],test[:,262:]]
        z=subprocess.run([WORK/'cover'],input=''.join('1253 '+' '.join(map(str,v))+'\n' for v in bonus[samples].reshape(-1,10)),text=True,capture_output=True,check=True)
        assert np.array_equal(np.array(z.stdout.split(),dtype='i4').reshape(-1,2),add['fair'][samples])
        count=len(samples)*(2+len(ids))
    else:count=0
    report=dict(n=n,variants=test.shape[1]-2,exhaustive=count,gradeChecks=int(n*test.shape[1]*10),distinctInputs=len(set(row[-1] for row in hashes)))
    writej(tag+'-audit.json',report)
    print('verified',tag,report,round(time.time()-st,1),flush=True)
if __name__=='__main__':
    for tag in sys.argv[2:]:
        if tag.startswith('p'):
            start=time.time()
            while any(not (HERE/f'{tag}-{suffix}.npz').exists() for suffix in ['exact','leader','multi']):
                if time.time()-start>540:raise TimeoutError(tag)
                time.sleep(4)
        audit(tag)
