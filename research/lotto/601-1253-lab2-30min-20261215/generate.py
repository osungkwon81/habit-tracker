from pathlib import Path
import sys,time,subprocess,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
work=Path(sys.argv[1])
def hashfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def now():
    return datetime.now(timezone.utc).isoformat()
def create(path):
    p,a,b=map(int,path.stem.split('-')[1:])
    assert path.stat().st_size==(b-a+1)*108452
    out=work/('idx-%d-%d-%d.dat'%(p,a,b))
    if not out.exists():
        tmp=out.with_suffix('.part')
        subprocess.run([work/'select',path,tmp,str(p),str(a),str(b)],check=True)
        tmp.rename(out)
    assert out.stat().st_size==(b-a+1)*86036
    return dict(p=p,a=a,b=b,raw=hashfile(path),ix=hashfile(out),time=now())
def main():
    manifest=dict(when=now(),sources={str(x):hashfile(x) for x in [Path('설계.md'),Path('generate.py'),Path('select.cpp'),Path('../1001-1250-case10-exact-swap-20261207/optimizer.cpp'),work/'select',work/'freeze.jar',Path('draws.tsv')]})
    Path('draw-lock.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    start=int(Path('start.utc').read_text())
    def paths():
        for p in range(1,49):
            lo,hi=(601,900) if p<=4 else (901,1000) if p<=8 else (1001,1253)
            for a in range(lo,hi+1,50):
                b=min(a+49,hi)
                path=work/f'raw-{p}-{a}-{b}.dat'
                while not path.is_file():
                    if time.time()>start+1710: return
                    time.sleep(1)
                yield path
    with ThreadPoolExecutor(max_workers=2) as ex, Path('stages.jsonl').open('x') as log:
        batch=[]
        for path in paths():
            batch.append(ex.submit(create,path))
            if len(batch)==2:
                for job in batch:
                    obj=job.result();print(json.dumps(obj),file=log,flush=True)
                    if obj['b'] in (900,1000,1253):print(obj['p'],obj['b'],round(time.time()-start),flush=True)
                batch=[]
        for job in batch: print(json.dumps(job.result()),file=log,flush=True)
if __name__=='__main__':main()
