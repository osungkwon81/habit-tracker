from protocol import *
import sys,subprocess
work=Path(sys.argv[1])
original=fixed()
ids=obj('special-lock.json')['ids'][len(original):]
for p in range(1,49):
    blocks=[]
    for e in ready(p):
        raw,ix=read(work,e)
        block='%s-%s-%s'%(p,e['a'],e['b'])
        file=work/f'post-{block}.dat'
        subprocess.run([work/'coverage',work/f'raw-{block}.dat',work/f'idx-{block}.dat',file,*map(str,ids)],check=True)
        area=np.fromfile(file,'<i4').reshape(len(raw),len(ids))
        spans=np.bitwise_count(np.bitwise_or.reduce(raw['m'][np.arange(len(raw))[:,None,None],ix['c'][:,ids]],axis=-1))
        blocks.append((area,spans))
    area,spans=[np.concatenate(c) for c in zip(*blocks)]
    assert np.all((area>194130)&(area<1941300)) and np.all((spans>=6)&(spans<=45))
    with Path(f'results/post-{p:02d}.npz').open('xb') as stream:np.savez_compressed(stream,area=area,spans=spans)
    print(utc(),p,flush=True)
