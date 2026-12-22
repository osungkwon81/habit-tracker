from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gzip, json, subprocess, sys
import numpy as np

HERE=Path(__file__).resolve().parent
WORK=Path(sys.argv[1]).resolve()
DTYPE=np.dtype([('grades','u1',(3,5)),('positions','<u2',(10,))])
CASES=range(1,1001)
CONTROLS=[0,1001,1002]

def replay(panel, ids=None):
    new=ids is not None
    path=WORK/f'{"new" if new else "old"}-{panel}.out'
    arg=','.join(map(str,ids)) if new else 'all'
    subprocess.run([WORK/'family',WORK,str(panel),arg,path],check=True)

def read(panel, count=1003):
    path=WORK/f'{"new" if panel>=6 else "old"}-{panel}.out'
    assert path.stat().st_size==253*count*DTYPE.itemsize
    return np.memmap(path,mode='r',dtype=DTYPE,shape=(253,count))

def measure(grades):
    final=grades[:,:,:,-1]
    return (final.sum(axis=-1)>0).sum(axis=(0,1)).astype(int), final.sum(axis=(0,1)).astype(int)

def save(name, value):
    (HERE/name).write_text(json.dumps(value,indent=2)+'\n')

def main():
    if '--replay-history' in sys.argv:
        with ThreadPoolExecutor(max_workers=4) as workers:
            list(workers.map(replay,range(6)))
    selection=np.stack([read(p)['grades'][:170] for p in range(4)])
    a,_=measure(selection[:2]); b,_=measure(selection[2:])
    hits,counts=measure(selection)
    def key(i):
        return (-min(a[i]-a[0],b[i]-b[0]),-hits[i],*[-n for n in counts[i,:4]],i)
    ranking=sorted(CASES,key=key)
    families=[next(i for i in ranking if (i-1)%4==m) for m in range(4)]
    upper=min(CASES,key=lambda i:(*[-n for n in counts[i,:3]],*key(i)))
    ids=sorted(set([*CONTROLS,*families,upper]))
    frozen=dict(primary=ranking[0],methods=families,upper=upper,ids=ids,
                selection=[dict(id=i,blockHits=[int(a[i]),int(b[i])],grade1to5=counts[i].tolist()) for i in ids])
    save('finalists.json',frozen)
    print('Frozen:',frozen,flush=True)
    with ThreadPoolExecutor(max_workers=2) as workers:
        list(workers.map(lambda p: replay(p,ids),[6,7]))
    cube=np.stack([read(p)['grades'] for p in range(6)])
    (HERE/'historical-grades.u8.gz').write_bytes(gzip.compress(cube.tobytes(),compresslevel=5,mtime=0))
    totals={}
    for name,block in [('selection',selection),('later',cube[:4,170:]),('otherSeeds',cube[4:6]),('six',cube)]:
        hit,grades=measure(block)
        totals[name]=[dict(id=i,hits=int(hit[i]),grade1to5=grades[i].tolist()) for i in range(1003)]
    out=json.dumps(totals,separators=(',',':')).encode()
    (HERE/'all-cases.json.gz').write_bytes(gzip.compress(out,mtime=0))

if __name__=='__main__':
    main()
