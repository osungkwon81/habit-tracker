from search import *
from concurrent.futures import ThreadPoolExecutor
def selected():
    if slot(12).exists():return [read(slot(12))['choices'][str(k)]['best']['spec'] for k in tiers]
    winners=[read(slot(11))['choices'][str(k)]['best'] for k in tiers]
    path=Path('records/review12.jsonl')
    if path.exists():
        for l in path.open():
            if not l.endswith('\n'):continue
            k,v=json.loads(l)
            if priority(k,v)>priority(k,winners[k]):winners[k]=v
    return [v['spec'] for v in winners]
def capture(k,s):
    label=tag(k,s);dest=Path('boards')/(label+'.bin');summary=Path('logs')/(label+'.txt')
    if not dest.exists():
        print('capture',k,label,clock(time.time()),flush=True)
        with summary.open('w') as f:subprocess.run(['./runner','capture',str(k),rule(s),str(dest)],stdout=f,check=True)
        print('ready',k,clock(time.time()),flush=True)
    row=list(map(int,summary.read_text().split()))
    assert row[:2]==[152,18900] and len(row)==9 and dest.stat().st_size==18900*104
    return dict(k=k,name=ids[k],spec=s,path=str(dest),sha=digest(dest),log=str(summary),summary=digest(summary))
def publish():
    while not Path('data/set2.bin').exists():time.sleep(8)
    base=capture(-1,[0]*12)
    wait(start+21600-180)
    while not slot(11).exists():time.sleep(2)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(capture,tiers,selected()))
        while not slot(12).exists():time.sleep(1)
        results=list(pool.map(capture,tiers,selected()))
    save('records/locked.json',dict(at=clock(time.time()),program=digest('runner'),last=digest(slot(12)),frames=digest('data/set2.bin'),files=[base]+results))
    print('locked',clock(time.time()),flush=True)
if __name__=='__main__':publish()
