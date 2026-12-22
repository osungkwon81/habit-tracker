from study import *
from concurrent.futures import ThreadPoolExecutor
def capture(v):
    key=v['case'];path=f'boards/{key}.bin';log=f'logs/{key}.txt'
    if not Path(path).exists():
        print('start',key,clock(time.time()),flush=True)
        with open(log,'x') as f:
            subprocess.run(['./focus','freeze',rule(v['spec']),path],stdout=f,check=True)
    vals=list(map(int,Path(log).read_text().split()))
    assert vals[:2]==[152,18900] and len(vals)==17 and not any(vals[6:]) and Path(path).stat().st_size==18900*104
    print('ready',key,clock(time.time()),flush=True)
    return dict(case=key,path=path,sha=digest(path),log=log,check=digest(log))
def freeze():
    plan=read('records/plan.json')
    wait(plan['end']-750)
    while not slot(3).exists():time.sleep(1)
    ref=dict(case='2162',spec=[-1]+[0]*11)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(capture,[ref]+list(read(slot(3))['leaders'].values())))
        while not Path('records/final.json').exists():time.sleep(.5)
        final=read('records/final.json')
        boards=list(pool.map(capture,[ref]+list(final['leaders'].values())))
    save('records/boards.json',dict(config=digest('records/final.json'),items=boards,at=clock(time.time())))
    print('complete',clock(time.time()),flush=True)
if __name__=='__main__':freeze()
