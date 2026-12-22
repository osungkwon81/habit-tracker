from adaptive import *
def emit(k,rule):
    tag=identity(k,rule)
    dest='hands/'+tag+'.raw'
    if not Path(dest).is_file():
        with open('logs/'+tag+'.log','w') as f:
            subprocess.run(['./runner','publish',str(k),textspec(rule),dest],stdout=f,check=True)
    assert Path(dest).stat().st_size==21300*256
    logs=Path('logs/'+tag+'.log').read_text().splitlines()
    assert len(logs)==4 and sum(int(r.split()[2]) for r in logs)==154
    return dict(tier=k,rule=rule,file=dest,sha=digest(dest),verified=154)
def loadwinners(i):return {k:read(state(i))['tier'][str(k)]['winner'] for k in tiers}
def wait_for(i):
    while not state(i).exists():
        assert time.time()<start+i*1800+150
        time.sleep(4)
if __name__=='__main__':
    wait_for(5)
    hold=loadwinners(5)
    for k in tiers:
        d=emit(k,hold[k]['spec']);print('cache',k,clock(time.time()),flush=True)
    # Build only provisional leading boards, without grading or exposing recent draws to search.
    while not state(6).exists():
        assert time.time()<start+10900
        f=Path('runs/confirm6.jsonl')
        if f.exists():
            for row in f.open():
                if not row.endswith('\n'):continue
                k,o=json.loads(row)
                if priority(o)>priority(hold[k]):
                    hold[k]=o
            for k in tiers:
                emit(k,hold[k]['spec'])
        time.sleep(4)
    final=loadwinners(6)
    files=[emit(k,final[k]['spec']) for k in tiers]
    save('runs/locked.json',dict(ts=clock(time.time()),program=digest('runner'),state=digest(state(6)),files=files))
    print('frozen',clock(time.time()),flush=True)
