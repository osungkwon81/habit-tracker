from search import *
from concurrent.futures import ThreadPoolExecutor
def provisional():
    if slot(6).exists():
        return [read(slot(6))['choices'][str(k)]['best']['spec'] for k in tiers]
    values=[read(slot(5))['choices'][str(k)]['best'] for k in tiers]
    path=Path('records/review6.jsonl')
    if path.exists():
        for line in path.open():
            if not line.endswith('\n'):continue
            k,v=json.loads(line)
            if priority(v)>priority(values[k]):values[k]=v
    return [x['spec'] for x in values]
def record(k,s):
    key=label(k,s)
    dest=Path('boards')/(key+'.raw')
    log=Path('logs')/(key+'.txt')
    if not dest.exists():
        print('start',names[k],clock(time.time()),key,flush=True)
        with log.open('w') as f:subprocess.run(['./engine','save',str(k),serial(s),str(dest)],stdout=f,check=True)
        print('ready',names[k],clock(time.time()),key,flush=True)
    stats=list(map(int,log.read_text().split()))
    assert len(stats)==10 and stats[:2]==[152,18900] and dest.stat().st_size==18900*256
    return dict(k=k,name=names[k],spec=s,file=str(dest),sha=digest(dest),log=str(log),summary=digest(log),checks=stats[0])
def freeze():
    ht0=record(3,control)
    wait(start+10800-110)
    while not slot(5).exists():time.sleep(2)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(record,tiers,provisional()))
        while not slot(6).exists():time.sleep(1)
        final=list(pool.map(record,tiers,provisional()))
    save('records/locked.json',dict(at=clock(time.time()),program=digest('engine'),decision=digest(slot(6)),files=[ht0]+final))
    print('locked',clock(time.time()),flush=True)
if __name__=='__main__':freeze()
