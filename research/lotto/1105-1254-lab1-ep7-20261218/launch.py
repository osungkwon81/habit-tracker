from inputs import *
from concurrent.futures import ThreadPoolExecutor
def batch(tag,program,cols):
    folder=Path('runs')/tag
    files=[program+'.cpp',program,'inputs.py','launch.py',old/'domain.hpp',old/'increment.hpp']
    save(folder/'준비.json',dict(program=program,slots=cols,time=time.time(),files={str(f):sha(f) for f in files}))
    def gen(p):
        begin=time.time()
        f=folder/f'{p}.bin'
        if p!=2101:subprocess.run(['./'+program,str(p),str(f)],check=True)
        a=np.fromfile(f,typ)
        assert len(a)==150*cols and (np.bitwise_count(a['g'])==6).all() and a['g'].max()<1<<45
        assert (np.diff(np.sort(a['g'],axis=-1).astype('i8'),axis=-1)>0).all()
        save(f.with_suffix('.json'),dict(sha=sha(f),duration=time.time()-begin))
    for part,seq in zip(['main','extra'],groups):
        for f,h in read(f'state/{part}.json')['sources'].items():assert sha(f)==h
        with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(gen,seq))
        save(folder/(part+'.json'),dict(time=time.time(),seq=seq))
        print(tag,part,int(time.time()),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='X':batch('X','swaps',36)
    else:
        while not Path('runs/X/extra.json').exists():
            if time.time()>1797592798:raise TimeoutError()
            time.sleep(3)
        batch('W','walk',48)
