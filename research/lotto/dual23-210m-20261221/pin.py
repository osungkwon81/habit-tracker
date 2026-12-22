from pathlib import Path
import datetime as dt,time,hashlib,shutil,json
P=Path('../lab2-6h-20261220')
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def save(f,x):
    dest=Path(f);assert not dest.exists()
    tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=1));tmp.replace(dest)

def pin():
    old=read(P/'results/종료기록.json')['files']
    official=read('../lab2-RC-3h-20261221/base/frozen.json')['files']
    for d in ['base','data','logs','records','results','boards']:Path(d).mkdir()
    hashes={}
    for p in ['inputs.hpp','methods.hpp','prepare.cpp','draws.tsv','data/set0.bin','data/set1.bin','data/set2.bin','base/R5.tsv','base/groups.tsv','results/기본비교.csv','results/고정실험실.csv']:
        h=digest(P/p)
        assert h==old.get(p,official.get(p,official.get(str(P/p)))),p
        hashes[str(P/p)]=h
        if p.endswith(('.hpp','.cpp')):continue
        dest=p if not p.startswith('results/') else 'base/'+Path(p).name
        shutil.copyfile(P/p,dest);hashes[dest]=digest(dest)
    for n,h in official.items():
        if n.startswith('../') and n.endswith(('.hpp','.cpp')):
            assert digest(n)==h;hashes[n]=h
    hashes['실험계획.md']=digest('실험계획.md')
    save('base/pinned.json',hashes)
    print('pinned',len(hashes))
if __name__=='__main__':pin()
