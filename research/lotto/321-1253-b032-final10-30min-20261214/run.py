from collect import WORK,HERE,PREV,RECS,PANELS,writej,results,WIN
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import subprocess,sys,time,os,hashlib
OUT=np.dtype([('idx','<u2',(262,10)),('fair','<i4',5)])
coverage_ids=[0,257,258,259,260]
controls=[0,261,262,263]
def panel(args):
    tag,p=args
    file=WORK/f'{tag}-{p}.out'
    base,lo,hi=PANELS[tag]
    if not file.exists():
        subprocess.run([WORK/'final10',WORK/'draws.tsv',WORK/f'{tag}.in',file,str(lo),str(hi),str(p)],check=True)
    row=np.fromfile(file,dtype=OUT)
    assert len(row)==hi-lo+1
    return row
def score(tag):
    t=time.time()
    target=HERE/f'{tag}-all.npz'
    assert not target.exists()
    with ThreadPoolExecutor(max_workers=2) as e:
        stream=np.concatenate(list(e.map(panel,[(tag,i) for i in range(4)])))
    state=np.load(HERE/f'{tag}-pool.npz')
    idx=stream['idx']
    n=len(idx)
    group=state['group']
    assert idx.max()<260 and (np.diff(np.sort(idx,axis=-1),axis=-1)>0).all()
    assert np.all(idx[:,0,0]==0) and (idx[:,0,:5]==idx[:,259,:5]).all()
    assert (idx[:,97:113,:5]==idx[:,[0],:5]).all()
    if 'previous' in state:
        assert np.array_equal(group[np.arange(n)[:,None],idx[:,0]],state['previous'])
    fair=stream['fair']
    assert (fair[:,0,None]<=fair[:,1:]).all() and (fair[:,1]<=fair[:,2]).all()
    assert (fair[:,2:4]<=fair[:,4,None]).all()
    poolGrade=results(group,state['rounds'])
    grades=np.empty((n,264,10),dtype='u1')
    grades[:,:262]=poolGrade[np.arange(n)[:,None,None],idx]
    grades[:,262]=results(state['app'],state['rounds'])
    grades[:,263]=results(state['auto'],state['rounds'])
    with (WORK/f'{tag}-all.npz').open('xb') as f:
        np.savez_compressed(f,idx=idx,grades=grades,poolGrade=poolGrade,fair=fair,rounds=state['rounds'],panels=state['panels'])
    with target.open('xb') as f:f.write((WORK/f'{tag}-all.npz').read_bytes())
    print(tag,n,'round/seed pairs x 260; reference match',('previous' in state),'elapsed',round(time.time()-t,1),flush=True)
def reshape(h):
    return h.reshape(4,-1,*h.shape[1:])
def screen():
    b=np.load(HERE/'build-all.npz')
    grades=b['grades']
    hits=(grades>0).any(axis=-1)
    grouped=hits.reshape(4,4,120,264).sum(axis=(0,2))
    totals=grouped.sum(axis=0)
    high=((grades>0)&(grades<5)).sum(axis=(0,2))
    arms=[max(range(lo,min(lo+16,261)),key=lambda i:(totals[i],min(grouped[:,i]),high[i],-i)) for lo in range(1,261,16)]
    hashes=[hashlib.sha256(np.sort(b['idx'][:,i],axis=1).tobytes()).hexdigest() for i in range(261)]
    report=dict(winners=arms,observedDistinct=len(set(hashes)),hits=totals.tolist(),split=grouped.tolist(),high=high.tolist())
    writej('representatives.json',report)
    print('Representative hits:',[(j,int(totals[j])) for j in [0]+arms],len(set(hashes)),flush=True)
    return report
def choose(rep):
    state=np.load(HERE/'choose-all.npz')
    hits=(state['grades']>0).any(axis=-1)
    sections=hits.reshape(4,2,100,264).sum(axis=(0,2))
    diff=sections-sections[:,[0]]
    best=max(rep['winners'],key=lambda i:(min(diff[:,i]),sum(diff[:,i]),rep['hits'][i],-i))
    hashes={s:hashlib.sha256((HERE/s).read_bytes()).hexdigest() for s in ['계획.md','final10.cpp','run.py','collect.py','representatives.json']}
    record=dict(primary=best,compared=rep['winners'],sections=sections.tolist(),hashes=hashes,
        binary=hashlib.sha256((WORK/'final10').read_bytes()).hexdigest())
    writej('primary.json',record)
    print('Primary fixed',best,sections[:,best].tolist(),'vs C000',sections[:,0].tolist(),flush=True)
if __name__=='__main__':
    if sys.argv[2]=='train':
        score('build')
        rep=screen()
        score('choose')
        choose(rep)
    else:
        import json
        selection=json.loads((HERE/'primary.json').read_text())
        for src,h in selection['hashes'].items():assert hashlib.sha256((HERE/src).read_bytes()).hexdigest()==h
        assert selection['binary']==hashlib.sha256((WORK/'final10').read_bytes()).hexdigest()
        for tag in sys.argv[2:]:
            wait=time.time()
            while not (HERE/f'{tag}-pool.npz').exists():
                if time.time()-wait>540:raise TimeoutError(tag)
                time.sleep(3)
            score(tag)
