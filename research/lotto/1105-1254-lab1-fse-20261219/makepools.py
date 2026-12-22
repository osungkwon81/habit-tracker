from pathlib import Path
import sys, os, time, subprocess, hashlib, contextlib
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
wsdir=root.parent/'1105-1254-lab1-ws-20261219'
sys.path.insert(0,str(wsdir))
with contextlib.chdir(wsdir):
    import ws
o,np,read,save,sha,stamp=ws.o,ws.np,ws.read,ws.save,ws.sha,ws.stamp
seeds=ws.seeds[:71]
refs=['기존','F-057-013-05','S_A4800','E-002-079-10']
start=1797647915
end=start+7200
def initial():
    allold=read(wsdir/'종료기록.json')
    assert allold['archive']==sha(wsdir/'검증기록.json')
    assert all(c in allold['retained'] for c in refs)
    reg=read(wsdir/'검증기록.json')['files']
    for f in ('결과/기본성적.json','결과/추가성적.json','결과/최종선택.npz','part6/점검.json','part5/점검.json','bank.py','engine.py','phase6.py','contest.py'):
        assert reg[f]==sha(wsdir/f)
    for d in ['logs','work','state','cache','결과']:Path(d).mkdir()
    for k in seeds:
        f=f'state/{k}.ref'
        assert sha(wsdir/f)==reg[f]
        with open(f,'xb') as out:out.write((wsdir/f).read_bytes())
    sources=['makepools.py','계획.md',wsdir/'검증기록.json',wsdir/'종료기록.json',ws.old/'salts',o.cov/'draws.tsv']
    save('시작.json',dict(start=start,end=end,created=stamp(),check=[start+1800*j for j in range(1,5)],reference=refs,seed=seeds,training=[1105,1204],later=[1205,1254],salts=[hashlib.sha256(f'FSE-20261219-lab-{j}'.encode()).hexdigest()[:16] for j in range(1,5)],proof={str(k):sha(k) for k in sources}))
def pool(j):
    plan=read('시작.json')
    for p,h in plan['proof'].items():assert sha(p)==h
    salt=plan['salts'][j-1]
    d=Path(f'part{j}');d.mkdir(exist_ok=True)
    tag=f'w{j}'
    groups=['wheel','repair','forge','steps','crest','united']
    for f in groups:(Path('work')/(tag+f)).mkdir()
    save(d/'원본등록.json',dict(when=time.time(),jobs=seeds,salt=salt,groups=groups))
    def one(k):
        meta={}
        for f in groups:
            folder=root/'work'/(tag+f)
            raw=subprocess.check_output([str(ws.old/'salts'),str(k),str(folder),tag,salt],cwd=o.prev)
            fn=folder/f'{k}.bin'
            arr=np.fromfile(fn,o.dataTypeFor(244 if f=='united' else 48))
            assert len(raw)==14400000 and len(arr)==150 and (arr['basis']['qty']==12000).all()
            meta[f]=dict(hash=sha(fn),pool=hashlib.sha256(raw).hexdigest())
        save(fn.with_suffix('.json'),meta)
        print(j,k,stamp(),flush=True)
        return str(k),meta
    with ThreadPoolExecutor(max_workers=5) as ex:
        result=dict(ex.map(one,seeds))
    save(d/'원본완료.json',dict(when=time.time(),files=result))
    print('done',j,stamp(),flush=True)
if __name__=='__main__':
    initial()
    for j in range(1,5):
        while time.time()<start+(j-1)*1800:time.sleep(min(15,start+(j-1)*1800-time.time()))
        pool(j)
