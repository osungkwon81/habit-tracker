from protocol import *
import sys,subprocess
work=Path(sys.argv[1])
ids=fixed()
def one(p,info):
    blocks=[]
    for e in info:
        block='%s-%s-%s'%(p,e['a'],e['b'])
        raw,ix=read(work,e)
        file=work/f'areas-{block}.dat'
        subprocess.run([work/'coverage',work/f'raw-{block}.dat',work/f'idx-{block}.dat',file,*map(str,ids)],check=True)
        area=np.fromfile(file,'<i4').reshape(len(raw),len(ids))
        assert np.all((area>194130)&(area<10*194130))
        ind=ix['c'][:,ids]; masks=raw['m'][np.arange(len(raw))[:,None,None],ind]
        grades10=grades(masks.reshape(len(raw),-1),raw['r']).reshape(len(raw),len(ids),10)
        spans=np.bitwise_count(np.bitwise_or.reduce(masks,axis=2))
        left,right=np.triu_indices(10,k=1)
        overlap=np.bitwise_count(masks[:,:,left]&masks[:,:,right])
        assert (overlap<=5).all()
        blocks.append((area,ind,grades10,spans,overlap.sum(-1).astype('u1'),overlap.max(-1)))
    fields={k:np.concatenate(t) for k,t in zip(('area','ind','grades','spans','overlap','peak'),zip(*blocks))}
    if Path(f'results/p{p:02d}.npz').exists():
        assert np.array_equal(metric(fields['grades']),readscore(p)['last'][:,ids])
    with Path(f'results/cover-{p:02d}.npz').open('xb') as f:np.savez_compressed(f,**fields)
for p in [*range(9,49),*range(1,9)]:
    info=ready(p)
    while not info:
        if time.time()-int(Path('start.utc').read_text())>1730:break
        time.sleep(3)
        info=ready(p)
    if not info:continue
    if not Path(f'results/cover-{p:02d}.npz').exists():
        one(p,info)
        print(utc(),p,flush=True)
