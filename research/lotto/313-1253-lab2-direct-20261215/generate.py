from pathlib import Path
import sys,subprocess,time,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
def now():return datetime.now(timezone.utc).isoformat()
def digest(k):return hashlib.sha256(Path(k).read_bytes()).hexdigest()
def start():return int(Path('start.utc').read_text())
def save(path,data):
    with Path(path).open('x') as f:json.dump(data,f,indent=2,ensure_ascii=False,default=lambda v:v.tolist())
def read(path):return json.loads(Path(path).read_text())
def freeze(path,params,src):
    save(path,dict(time=now(),sources={str(k):digest(k) for k in src},**params))
def interval(p):
    if p<=6:return (313,700)
    if p<=12:return (701,1000)
    return (1001,1253)
def run(arg):
    work,p,a,b=arg
    block=f'{p}-{a}-{b}'
    file=work/f'raw-{block}.dat'
    ix=work/f'ix-{block}.dat'
    assert file.stat().st_size==(b-a+1)*108452
    if not ix.exists():
        tmp=ix.with_suffix('.part')
        subprocess.run([work/'tourney',file,tmp,str(p),str(a),str(b)],check=True)
        tmp.rename(ix)
    assert ix.stat().st_size==(b-a+1)*41020
    return dict(block=block,raw=digest(file),ix=digest(ix),selected=now())
def queue(work):
    for p in range(1,73):
        left,right=interval(p)
        jobs=[]
        for a in range(left,right+1,50):
            b=min(a+49,right)
            while not (work/f'raw-{p}-{a}-{b}.dat').exists():
                if time.time()>start()+1680:return
                time.sleep(1)
            jobs.append((work,p,a,b))
        yield p,jobs
if __name__=='__main__':
    work=Path(sys.argv[1])
    Path('results').mkdir(exist_ok=True)
    freeze('selection-lock.json',{},['설계.md','tourney.cpp','prior7.hpp','generate.py','Freeze.kt','draws.tsv','freeze.sha256','../1001-1250-case10-exact-swap-20261207/optimizer.cpp',work/'tourney',work/'freeze.jar'])
    with ThreadPoolExecutor(max_workers=2) as pool,open('selected.jsonl','x') as log:
        for p,jobs in queue(work):
            blocks=list(pool.map(run,jobs))
            print(json.dumps(dict(panel=p,blocks=blocks)),file=log,flush=True)
            print(now(),p,len(blocks),int(time.time()-start()),flush=True)
    save('selection-done.json',dict(time=now(),last=p))
