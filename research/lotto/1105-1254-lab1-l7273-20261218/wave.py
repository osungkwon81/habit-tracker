from freeze import *
from concurrent.futures import ThreadPoolExecutor
import subprocess
typ=np.dtype([('g','<u8',10),('v','<i4',2)])
def file(tag,p):return work/f'runs/{tag}/{p}.bin'
def items(tag,p,cols):
    a=np.fromfile(file(tag,p),typ)
    assert a.size==150*cols
    return a.reshape(150,cols)
def run(tag,exe,cols,threads):
    handles=work/'runs'/tag
    inp=[exe,exe+'.cpp','domain.hpp','wave.py',sf/'scratch/cross.inc',orig/'hybrid.cpp',orig/'scratch/search.inc',orig/'scratch/relabel.inc',cov/'pool.hpp',cov/'exact.hpp',cov/'common.hpp','실험계획.md']
    save(handles/'등록.json',dict(time=time.time(),files={str(f):sha(f) for f in inp},cols=cols,group=groups))
    def simulate(p):
        fn=file(tag,p)
        if p==2101:assert fn.exists()
        else:
            assert not fn.exists()
            subprocess.run(['./'+exe,str(p),str(fn)],check=True)
        u=items(tag,p,cols)
        g=u['g']; v=u['v']
        assert (np.bitwise_count(g)==6).all() and g.max()<1<<45
        assert (np.diff(np.sort(g,axis=-1).astype('i8'),axis=-1)>0).all()
        assert (v>0).all() and (v[:,:,0]<1941300).all() and (v[:,:,1]<N).all()
        save(fn.with_suffix('.json'),dict(time=time.time(),sha=sha(fn)))
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for name,seq in zip(['main','extra'],groups):
            hashes=read('state/'+name+'.json')['hashes']
            for f,h in hashes.items():assert sha(f)==h,f
            list(pool.map(simulate,seq))
            print(name,'finished',tag,time.time(),flush=True)
if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
