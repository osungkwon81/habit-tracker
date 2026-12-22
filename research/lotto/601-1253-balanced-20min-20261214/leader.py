from screen import HERE, WORK, OUT, POOL, write_json, evaluate
from metrics import merge,compare,summarize
from field import others
import json,sys,subprocess,hashlib
import numpy as np

def load_leader(d,idx):
    fragments=[np.load(HERE/f'fresh{i}-field.npz') for i in [1,2,3]]
    g=np.concatenate([f['grades'][:,:,idx] for f in fragments])
    hashes=np.concatenate([f['hashes'][:,idx] for f in fragments])
    if idx in d['methods']:
        j=d['methods'].tolist().index(idx)
        assert np.array_equal(d['grades'][:,:,j],g)
        picks=d['games'][:,:,j]
        exact=d['covered'][:,:,j]
    else:
        picks=[]
        for p in d['panels']:
            rows=np.fromfile(WORK/f'missing-{p}.out',OUT).reshape(253,len(others))
            picks.append(rows['games'][:,others.index(idx)].copy())
        picks=np.stack(picks)
        assert np.array_equal(g,evaluate(picks,1001,1253))
        lines=''.join(str(1001 if i==0 else 0)+' '+' '.join(map(str,games))+'\n' for i,games in enumerate(picks.reshape(-1,10)))
        run=subprocess.run([WORK/'cover'],input=lines,capture_output=True,text=True,check=True)
        exact=np.array(run.stdout.split(),dtype='i4').reshape(picks.shape[:2])
        assert (exact>0).all() and (exact<8145060).all()
        for key,v in [('grades',g),('games',picks),('covered',exact)]:
            d[key]=np.concatenate([d[key],np.expand_dims(v,axis=2)],axis=2)
        d['methods']=np.append(d['methods'],idx)
    for k,sample in enumerate(picks):
        assert hashlib.sha256(np.sort(sample,axis=-1).tobytes()).hexdigest().encode()==hashes[k]
    np.savez_compressed(HERE/'leader.npz',games=picks,grades=g,covered=exact,model=idx,rounds=d['rounds'],panels=d['panels'])

def main():
    idx=json.loads((HERE/'field-summary.json').read_text())['empirical']
    stress=sys.argv[2]=='stress'
    if stress:
        d=merge(['stress1'])
    else:
        d=merge(['fresh1','fresh2','fresh3'])
        load_leader(d,idx)
    ref=0
    b=d['methods'].tolist().index(ref)
    c=d['methods'].tolist().index(idx)
    stats=summarize(d)['models'][idx]
    agg=dict(id=idx,stats=stats,vs=compare(d,idx,[0,388,385]))
    h=(d['grades']>0).any(axis=-1)
    w=d['covered'].astype(float)*100/8145060
    gain=w[:,:,c]-w[:,:,b]
    agg['deltaFairPP']=gain.mean()
    agg['deltaFairRangePP']=np.quantile(gain,[0,.10,.50,.90,1]).tolist()
    agg['commonGames']=np.equal(d['games'][:,:,b,:,None],d['games'][:,:,c,None,:]).sum(axis=(-2,-1)).mean()
    agg['drawWinsTiesLosses']=[int(op(h[:,:,c].sum(axis=0),h[:,:,b].sum(axis=0)).sum()) for op in [np.greater,np.equal,np.less]]
    agg['hitDiffBySeed']=(h[:,:,c].sum(axis=1)-h[:,:,b].sum(axis=1)).tolist()
    write_json('leader-'+sys.argv[2]+'.json',agg)
    print(sys.argv[2],idx,stats['hits'],agg['hitDiffBySeed'],agg['deltaFairPP'],agg['vs'][0])
if __name__=='__main__':main()
