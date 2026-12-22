from loop import *

def locked(i):
    return {int(k):v['best'] for k,v in read(slot(i))['choices'].items()}

def bake(k,winner,flat):
    s=winner['spec']
    label=tag(k,s,flat)
    dest=Path('boards')/(label+'.raw')
    log=Path('logs')/(label+'.txt')
    if not dest.exists():
        print('capture',clock(time.time()),label,flush=True)
        with log.open('w') as out:
            subprocess.run(['./engine','capture',str(k),textspec(s),str(dest),str(int(flat))],stdout=out,check=True)
    lines=[list(map(int,row.split())) for row in log.read_text().splitlines()]
    assert dest.stat().st_size==126*150*260
    assert [r[:4] for r in lines]==[[955,2001,1,2400],[1106,2101,151,15000],[1106,3001,1,1500]]
    return dict(k=k,spec=s,flat=flat,file=str(dest),sha=digest(dest),log=str(log),summary=digest(log),audits=sum(r[2] for r in lines))

def provisional():
    table=locked(3)
    path=Path('records/review4.jsonl')
    if path.exists():
        for line in path.open():
            if not line.endswith('\n'):continue
            k,v=json.loads(line)
            if priority(v)>priority(table[k]):table[k]=v
    return table

def publish():
    while not slot(3).exists():time.sleep(3)
    done=set()
    while not slot(4).exists():
        proposals=provisional()
        job=next(((k,proposals[k],f) for f in (False,True) for k in levels if tag(k,proposals[k]['spec'],f) not in done),None)
        if not job:
            time.sleep(2)
            continue
        k,x,f=job
        capture=bake(k,x,f)
        print('ready',clock(time.time()),capture['file'],flush=True)
        done.add(tag(k,x['spec'],f))
    final=locked(4)
    rows=[bake(k,final[k],f) for f in (False,True) for k in levels]
    save('records/locked.json',dict(at=clock(time.time()),selection=digest(slot(4)),engine=digest('engine'),history=digest('data/past.bin'),files=rows))
    print('locked',clock(time.time()),len(rows),flush=True)

if __name__=='__main__':publish()
