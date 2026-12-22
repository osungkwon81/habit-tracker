from stats import *
work=Path(sys.argv[1])
gate=read('gate-pick.json')['selected']
ids=read('signal-lock.json')['selected']
selection=list(dict.fromkeys([i*2+k for i in ids for k in range(2)]))
freeze('extra-lock.json',dict(ids=selection,gate=gate),['extra.cpp','extra.py','cover.cpp','gate-pick.json','signal-lock.json',work/'extra'])
for p in range(13,73):
    while not Path(f'results/gate-{p:02d}.npz').is_file():
        if Path('gate-done.json').exists():break
        if time.time()>start()+1730:raise TimeoutError(p)
        time.sleep(2)
    if not Path(f'results/gate-{p:02d}.npz').exists():break
    lines=np.concatenate((loadup(p)['ix'][:,selection],gated(p)['ix'][:,gate:gate+1]),axis=1)
    blocks=getblocks(p);cells=[]
    for e in blocks:
        tag=e['block'];a,b=map(int,tag.split('-')[1:])
        x=work/f'addon-{tag}.input';y=work/f'addon-{tag}.output'
        lines[a-1001:b-1000].tofile(x)
        subprocess.run([work/'extra',work/f'raw-{tag}.dat',x,y,str(lines.shape[1])],check=True)
        cells.append(np.fromfile(y,'<i4').reshape(b-a+1,len(selection)+1,3))
    values=np.concatenate(cells)
    assert (values[:,:-1,1]==113500).all() and (values[:,:-1,2]==2350).all()
    with Path(f'results/extra-{p:02d}.npz').open('xb') as f:np.savez_compressed(f,areas=values)
    print(now(),p,flush=True)
save('extra-done.json',dict(time=now(),last=p))
