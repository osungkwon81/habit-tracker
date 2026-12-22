from metrics10 import *
from math import comb
def profile():
    tags=['build','choose']+[f'p{i}' for i in range(2,31,4)]
    stored={}
    for tag in tags:
        d=load_chunk(tag)
        v=selections(d,[0,68,96,262])
        assert np.array_equal(results(v,d['rounds']),d['grades'][:,[0,68,96,262]])
        first=(d['grades'][:,[0,68,96,262],:5]>0).any(axis=2)
        win=(d['grades'][:,[0,68,96,262]]>0).any(axis=2)
        y=win.reshape(4,-1,4).sum(axis=1)
        r=np.bitwise_count(np.bitwise_or.reduce(v,axis=2))
        selected=d['idx'][:,96]
        stored[tag]=dict(first=first.sum(axis=0).tolist(),full=y.sum(axis=0).tolist(),seeds=y.tolist(),numbers=r.mean(axis=0).tolist(),
              band96=[int((selected<160).sum()),int(((selected>=160)&(selected<220)).sum()),int((selected>=220).sum())])
    seeds=np.concatenate([np.array(stored[t]['seeds']) for t in tags[2:]])
    stored['seedCountVsApp']=[int(f(seeds[:,2],seeds[:,3]).sum()) for f in [np.greater,np.equal,np.less]]
    stored['seedCountVsB032']=[int(f(seeds[:,2],seeds[:,0]).sum()) for f in [np.greater,np.equal,np.less]]
    stored['firstTotal']=np.sum([stored[t]['first'] for t in tags[2:]],axis=0).tolist()
    stored['meanUnique']=np.mean([stored[t]['numbers'] for t in tags[2:]],axis=0).tolist()
    print(stored['build']['full'],stored['choose']['full'],stored['seedCountVsApp'],stored['firstTotal'],stored['meanUnique'],flush=True)
    writej('focus.json',stored)
    vals=[]
    for t in tags[2:]:
        d=load_chunk(t)
        vals.append(exact(selections(d,[68]))[:,0])
    writej('coverage68.json',dict(overall=pct(np.concatenate(vals)),new16=pct(np.concatenate(vals[4:]))))
if __name__=='__main__':profile()
