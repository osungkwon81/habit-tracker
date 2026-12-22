from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gzip, hashlib, json, subprocess, sys
import numpy as np

HERE=Path(__file__).resolve().parent
WORK=Path(sys.argv[1]).resolve()
DRAWS=np.loadtxt(WORK/'draws.tsv',dtype=int)
assert DRAWS.shape==(1253,8) and np.array_equal(DRAWS[:,0],np.arange(1,1254))
WIN=np.array([sum(1<<(int(v)-1) for v in row[1:7]) for row in DRAWS],dtype=np.uint64)
BONUS=np.array([1<<(int(row[7])-1) for row in DRAWS],dtype=np.uint64)
OUT=np.dtype([('games','<u8',10),('covered','<i4')])
POOL=np.dtype([('seed','>u8'),('hash','S64'),('app','>u8',20),('auto','>u8',10),('focus','>u8'),
               ('features',[('mask','>u8'),('scores','>f8',5)],12000),('uniform','>u8',12000)])
assert POOL.itemsize==672320
CONTROLS=[0,385,386,387,388]
def write_json(name,obj):
    (HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def stream(p,a,b,ids,tag):
    path=WORK/f'{tag}-{p}.out'
    if path.exists():raise FileExistsError(path)
    arg='all' if ids is None else ','.join(map(str,ids))
    subprocess.run([WORK/'balanced',WORK,str(p),str(a),str(b),arg,path],check=True)
def generate(panels,a,b,ids,tag):
    with ThreadPoolExecutor(max_workers=2) as e:
        list(e.map(lambda p:stream(p,a,b,ids,tag),panels))
def records(panels,a,b,ids,tag):
    return np.stack([np.fromfile(WORK/f'{tag}-{p}.out',dtype=OUT).reshape(b-a+1,len(ids)) for p in panels])
def evaluate(games,a,b):
    shape=(1,b-a+1)+(1,)*(games.ndim-2)
    win=WIN[a-1:b].reshape(shape)
    bonus=BONUS[a-1:b].reshape(shape)
    m=np.bitwise_count(games&win)
    return np.select([m==6,(m==5)&((games&bonus)!=0),m==5,m==4,m==3],np.array([1,2,3,4,5],dtype=np.uint8),default=0).astype('u1')
def counts(g):
    return np.stack([(g==i).sum(axis=-1) for i in range(1,6)],axis=-1)
def summarize(g,ids):
    hits=(g>0).any(axis=-1)
    blocks=np.split(hits,hits.shape[1]//100,axis=1)
    grades=counts(g).sum(axis=(0,1))
    return [dict(id=i,hits=int(hits[:,:,j].sum()),blocks=[int(part[:,:,j].sum()) for part in blocks],
                 perSeed=hits[:,:,j].sum(axis=1).tolist(),grade1to5=grades[j].tolist()) for j,i in enumerate(ids)]

def main():
    if '--run-search' in sys.argv:
        generate([0,1],601,900,None,'search')
    all_ids=list(range(389))
    search=records([0,1],601,900,all_ids,'search')
    distinct=len({hashlib.sha256(np.sort(search['games'][:,:,i],axis=-1).tobytes()).digest() for i in range(385)})
    print('Distinct time series:',distinct,flush=True)
    g=evaluate(search['games'],601,900)
    table=summarize(g,all_ids)
    def key(i):
        row=table[i]
        return row['hits'],min(row['blocks']),sum(row['grade1to5'][:4]),-i
    best=[max([i for i in range(1,384) if i%8==m],key=key) for m in range(8)]+[384]
    ids=sorted(best+CONTROLS)
    write_json('shortlist.json',dict(arms=best,models=ids,distinctIncludingBaseline=distinct))
    (HERE/'screening.json.gz').write_bytes(gzip.compress(json.dumps(table,separators=(',',':')).encode(),mtime=0))
    (HERE/'screening-grades.u8.gz').write_bytes(gzip.compress(g.tobytes(),mtime=0))
    print('Shortlist',[(k,table[k]['hits']) for k in ids],flush=True)
    generate([0,1],901,1000,ids,'tune')
    val=records([0,1],901,1000,ids,'tune')
    checks=summarize(evaluate(val['games'],901,1000),ids)
    by_id={v['id']:v for v in checks}
    def validation_key(i):
        diffs=[v-w for v,w in zip(by_id[i]['perSeed'],by_id[0]['perSeed'])]
        return min(diffs),sum(diffs),table[i]['hits'],-i
    primary=max(best,key=validation_key)
    write_json('frozen.json',dict(primary=primary,models=ids,selection=checks,
               scriptSha=hashlib.sha256((HERE/'balanced.cpp').read_bytes()).hexdigest(),
               planSha=hashlib.sha256((HERE/'plan.md').read_bytes()).hexdigest()))
    print('FROZEN',primary,[(x['id'],x['perSeed']) for x in checks],flush=True)
if __name__=='__main__':main()
