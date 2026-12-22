from protocol import *
import subprocess,sys
dtype=np.dtype([('picks','<u2',(6,10)),('area','<i4',(6,))])
labels=['현행 3장','현행 7장','A28 3장','A28 7장','상위 1장','보충 1장']
def store(p,rows):
    data={key:np.concatenate(block) for key,block in zip(('picks','area','grades','from160','from48','span'),zip(*rows))}
    with Path(f'results/direct-{p:02d}.npz').open('xb') as f:np.savez_compressed(f,**data)
def evaluate(raw,d,first,mid,base,primary):
    x=d['picks'];n=len(raw)
    for i in range(4):
        k=3 if i%2==0 else 7
        assert np.array_equal(x[:,i,:k],(base if i<2 else primary)[:,:k])
    assert (np.diff(np.sort(x.astype(int),axis=2),axis=2)>0).all()
    g=raw['m'][np.arange(n)[:,None,None],x]
    grade=grades(g.reshape(n,-1),raw['r']).reshape(x.shape)
    def has(stage):
        return (x[:,:,:,None]==stage[:,:,None,:]).any(-1)
    spans=np.bitwise_count(np.bitwise_or.reduce(g,axis=2))
    return x,d['area'],grade,has(first),has(mid),spans
if __name__=='__main__':
    work=Path(sys.argv[1])
    primary=fixed()[2]
    save('direct-lock.json',dict(time=utc(),case=case(primary),sources={str(k):digest(k) for k in [work/'direct',work/'frozen.hpp','direct.cpp','direct.py','추가설계.md','fixed.json']}))
    for p in range(1,49):
        info=ready(p)
        while not info:
            if time.time()>int(Path('start.utc').read_text())+1700: raise TimeoutError(p)
            time.sleep(4)
            info=ready(p)
        rows=[]
        for e in info:
            raw,ix=read(work,e)
            block='%s-%s-%s'%(p,e['a'],e['b']);file=work/f'direct-{block}.dat'
            subprocess.run([work/'direct',work/f'raw-{block}.dat',work/f'idx-{block}.dat',file,str(primary)],check=True)
            d=np.fromfile(file,dtype=dtype)
            first=ix['a'][:,[0,0,primary//80,primary//80,0,0]]
            mid=ix['b'][:,[0,0,primary//10,primary//10,0,0]]
            rows.append(evaluate(raw,d,first,mid,ix['c'][:,0],ix['c'][:,primary]))
        store(p,rows);print(utc(),p,flush=True)
