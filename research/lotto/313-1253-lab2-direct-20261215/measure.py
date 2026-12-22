from score import *
work=Path(sys.argv[1])
while not Path('candidates.json').is_file():
    if time.time()>start()+1450:raise TimeoutError('case selection')
    time.sleep(3)
ids=validate('candidates.json')['ids']
freeze('measure-lock.json',dict(ids=ids),['candidates.json','measure.py','cover.cpp',work/'cover'])
def measure(p,blocks):
    rows=[]
    for block in blocks:
        tag=block['block']
        raw,ix=rawidx(work,block)
        ix=ix[:,ids]
        path=work/f'area-{tag}.dat'
        subprocess.run([work/'cover',work/f'raw-{tag}.dat',work/f'ix-{tag}.dat',path,*map(str,ids)],check=True)
        area=np.fromfile(path,dtype='<i4').reshape(len(raw),len(ids),3)
        mask=raw['m'][np.arange(len(raw))[:,None,None],ix]
        prizes=grade(mask.reshape(len(raw),-1),raw['r']).reshape(mask.shape)
        used=np.bitwise_count(np.bitwise_or.reduce(mask,axis=-1))
        a,b=np.triu_indices(10,k=1)
        peak=np.bitwise_count(mask[:,:,a]&mask[:,:,b]).max(axis=-1)
        assert (peak<=5).all() and np.array_equal(area[:,:,1]==113500,peak<=1) and np.array_equal(area[:,:,2]==2350,peak<=3)
        donor=np.ones((len(raw),12000),dtype=np.uint8)
        donor[np.arange(len(raw))[:,None],raw['src']]=0
        donor10=donor[np.arange(len(raw))[:,None,None],ix].sum(-1,dtype=np.uint8)
        src=np.zeros_like(donor)
        src[np.arange(len(raw))[:,None],raw['app_a']]=1
        outside=1-src[np.arange(len(raw))[:,None,None],ix]
        rows.append((area,prizes,used,peak,ix,donor10,outside))
    result={k:np.concatenate(v) for k,v in zip(('area','grades','span','peak','picks','donor','outside'),zip(*rows))}
    if Path(f'results/score-{p:02d}.npz').exists():
        assert np.array_equal(counts(result['grades']),scored(p)['final'][:,ids])
    with Path(f'results/area-{p:02d}.npz').open('xb') as out:np.savez_compressed(out,**result)
    print(now(),p,flush=True)
done=0
for p in [*range(13,37),*range(1,13),*range(37,73)]:
    blocks=getblocks(p)
    if not blocks:break
    measure(p,blocks)
    done=p
save('areas-done.json',dict(time=now(),last=done))
