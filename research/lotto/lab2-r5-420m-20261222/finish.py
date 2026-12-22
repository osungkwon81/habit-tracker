from study import *
refid='R5-F52-6A'
def capture(v):
    key=v['case'];path=f'boards/{key}.bin';log=f'logs/{key}.txt'
    if not Path(path).exists():
        print('freeze',key,clock(time.time()),flush=True)
        with open(log,'x') as f:
            subprocess.run(['./r5','freeze',rule(v['spec']),path],stdout=f,check=True)
        print('ready',key,clock(time.time()),flush=True)
    vals=list(map(int,Path(log).read_text().split()))
    assert vals[:2]==[153,23700] and len(vals)==17 and not any(vals[6:]) and Path(path).stat().st_size==23700*104
    return dict(case=key,path=path,sha=digest(path),log=log,check=digest(log))
def build():
    assert read('records/plan.json')['files']['r5']==digest('r5')
    ref=read('records/reference.json')['review'];assert ref['case']==refid
    baseline=capture(ref)
    for i in range(1,15):
        while not slot(i).exists():time.sleep(1)
        for v in read(slot(i))['leaders'].values():
            if not Path('boards/'+v['case']+'.bin').exists():capture(v)
    while not Path('records/leaders.json').exists():time.sleep(.5)
    leaders=read('records/leaders.json')
    items=[baseline]+[capture(v) for v in leaders['leaders'].values()]
    save('records/boards.json',dict(config=digest('records/leaders.json'),items=items,at=clock(time.time())))
    print('complete',clock(time.time()),flush=True)
if __name__=='__main__':build()
