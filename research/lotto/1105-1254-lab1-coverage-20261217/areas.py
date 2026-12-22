from panels import *
from concurrent.futures import ThreadPoolExecutor
def area(p):
    return np.fromfile(f'area/{p}.dat','<i4').reshape(150,141)
def measure(p):
    dest=Path(f'area/{p}.dat')
    assert not dest.exists()
    tmp=dest.with_suffix('.temp')
    subprocess.run(['./measure',str(p),'150',str(tmp)],check=True)
    z=np.fromfile(tmp,'<i4').reshape(150,141)
    assert (z>0).all() and (z<8145060).all()
    assert (np.diff(z[:,-2])>=0).all() and (z[:,135:139:2]==1875065).all()
    assert (z[:,2::2]>=z[:,0,None]).all()
    assert (z[:,2::2]-z[:,0,None]<=z[:,1::2]).all()
    tmp.rename(dest)
if __name__=='__main__':
    deadline=int(sys.argv[1])
    queue=[]
    with ThreadPoolExecutor(max_workers=2) as t:
        for p in range(2101,2197):
            while not Path(f'aggregate/{p}.json').exists() and time.time()<deadline:
                if Path('completed.json').exists():break
                time.sleep(3)
            if not Path(f'aggregate/{p}.json').exists() or time.time()>=deadline:break
            if len(queue)>=2:queue.pop(0).result()
            queue.append(t.submit(measure,p))
        for q in queue:q.result()
