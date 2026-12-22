from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gzip, hashlib, json, subprocess, sys
import numpy as np

HERE=Path(__file__).resolve().parent
WORK=Path(sys.argv[1])
IDS=list(range(1001))
dtype=np.dtype([('grades','u1',(3,5)),('positions','<u2',(10,))])
assert dtype.itemsize==35

def batch(panel,ids):
    new=len(ids)!=1001
    path=WORK/f'{"new" if new else "all"}-{panel}.out'
    if path.exists(): raise FileExistsError(path)
    subprocess.run([WORK/'compare',WORK,str(panel),'1001','1253',','.join(map(str,ids)) if new else 'all',path],check=True)
    assert path.stat().st_size==253*len(ids)*dtype.itemsize
    return np.memmap(path,mode='r',dtype=dtype,shape=(253,len(ids)))

def metrics(cube):
    # panel, round, model, stage, grade
    return ((cube[:,:,:,-1].sum(axis=-1)>0).sum(axis=(0,1)),cube.sum(axis=(0,1)))

def short(row,hit,counts):
    return dict(id=row,hits=int(hit),grade1to5=counts[2].tolist(),stageGrade1to5=counts.tolist())

def main():
    with ThreadPoolExecutor(max_workers=4) as executor:
        history=list(executor.map(lambda p:batch(p,IDS),range(4)))
    cube=np.stack([m['grades'] for m in history])
    h,c=metrics(cube[:2,:170])
    ranked=sorted(IDS[1:],key=lambda i:(-int(h[i]),*[-int(x) for x in c[i,2,:4]],i))
    families=[next(i for i in ranked if (i-1)//4%5==m) for m in range(5)]
    finalists=sorted({0,301,*families})
    freeze=dict(primary=ranked[0],familyWinners=families,selected=finalists,
                selectionBatchCount=340,selectionResults=[short(i,h[i],c[i]) for i in finalists])
    encoded=(json.dumps(freeze,indent=2)+'\n').encode()
    (HERE/'finalists.json').write_bytes(encoded)
    print('frozen',finalists,'primary',ranked[0],flush=True)
    totals={}
    for label,cut in [('selection',cube[:2,:170]),('oldSeedsLater',cube[:2,170:]),
                      ('otherOldSeeds',cube[2:]),('allFour',cube),('fourLater',cube[:,170:])]:
        h,c=metrics(cut)
        totals[label]=[short(i,h[i],c[i]) for i in IDS]
    payload=json.dumps(totals,separators=(',',':')).encode()
    (HERE/'all-cases.json.gz').write_bytes(gzip.compress(payload,mtime=0))
    # Keep grade counts for every round/seed/case, including cases that failed the screening.
    (HERE/'historical-grades.u8.gz').write_bytes(gzip.compress(cube.tobytes(),compresslevel=5,mtime=0))
    return finalists

if __name__=='__main__': main()
