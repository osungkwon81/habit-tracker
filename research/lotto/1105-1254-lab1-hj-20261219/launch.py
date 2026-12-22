from pathlib import Path
import time,contextlib,sys,hashlib,subprocess,os
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
prior=here.parent/'1105-1254-lab1-fse-20261219'
sys.path.insert(0,str(prior))
with contextlib.chdir(prior):
    import makepools as mp
    import sources as src
    import search as last
ws,o,np=mp.ws,mp.o,mp.np
read,save,sha,stamp,write=mp.read,mp.save,mp.sha,mp.stamp,src.write
seeds=mp.seeds
start=1797660047
end=start+18000
controls=['기존','H-033-096-05','J-032-107-02']
def init():
    old=read(prior/'종료기록.json')
    assert old['archive']==sha(prior/'검증기록.json') and all(x in old['models'] for x in controls)
    proof=read(prior/'검증기록.json')['files']
    for f in ['makepools.py','sources.py','search.py','route2.py','route4.py','결과/고정게임.npz','결과/통합.json','part4/조건.json','part2/조건.json']:
        assert sha(prior/f)==proof[f]
    for d in ['state','work','logs','cache','결과']:Path(d).mkdir()
    for k in seeds:
        s=f'state/{k}.ref'
        assert sha(prior/s)==proof[s]
        with open(s,'xb') as f:f.write((prior/s).read_bytes())
    files=['계획.md','launch.py',prior/'종료기록.json',prior/'검증기록.json',prior/'makepools.py',ws.old/'salts',o.cov/'draws.tsv']
    save('시작.json',dict(start=start,created=stamp(),end=end,checks=[start+1800*i for i in range(1,11)],controls=controls,seed=seeds,training=[1105,1204],later=[1205,1254],salts=[hashlib.sha256(('HJ-new-1219-v1-'+str(k)).encode()).hexdigest()[:16] for k in range(1,11)],proof={str(f):sha(f) for f in files}))
if __name__=='__main__':
    init()
    mp.root=here
    for stage in range(1,11):
        mp.pool(stage)
