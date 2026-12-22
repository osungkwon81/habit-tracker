from search import *
from concurrent.futures import ThreadPoolExecutor
def capture(k):
    s=read(slot(6) if slot(6).exists() else slot(5))['choices'][str(k)]['best']['spec']
    return materialize(k,s)
def materialize(k,s):
    name=tag(k,s);dest=Path('boards')/(name+'.bin');summary=Path('logs')/(name+'.txt')
    if not dest.exists():
        print('capture',k,name,clock(time.time()),flush=True)
        with summary.open('x') as f:
            subprocess.run(['./runner','capture',str(k),rule(s),str(dest)],stdout=f,check=True)
        print('ready',k,clock(time.time()),flush=True)
    row=list(map(int,summary.read_text().split()))
    assert row[:2]==[152,18900] and len(row)==11 and dest.stat().st_size==18900*104
    return dict(k=k,name=ids[k],spec=s,path=str(dest),sha=digest(dest),log=str(summary),summary=digest(summary))
def publish():
    wait(start+10800-775)
    while not slot(5).exists():time.sleep(2)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(capture,tiers))
        while not slot(6).exists():time.sleep(.5)
        results=list(pool.map(capture,tiers))
    save('records/locked.json',dict(at=clock(time.time()),program=digest('runner'),last=digest(slot(6)),frames=digest('data/set2.bin'),files=results))
    print('locked',clock(time.time()),flush=True)
if __name__=='__main__':publish()
