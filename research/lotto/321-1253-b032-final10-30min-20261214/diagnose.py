from metrics10 import *
from math import comb
def diagnose(label,tags):
    field=json.loads((HERE/'field.json').read_text())
    d=read_many(tags)
    pool=(d['poolGrade']>0).sum(axis=1)
    hit=(d['grades']>0).any(axis=-1)
    n=len(hit)
    chance=np.array([1-comb(260-int(k),10)/comb(260,10) for k in pool])
    k=pool>0
    assert not (hit[:,:262]&~k[:,None]).any()
    summary=dict(batches=n,qualified=int(k.sum()),rawAverage=pool.mean(),median=float(np.median(pool)),poolSd=float(pool.std()),
                 conditionalUniform=chance[k].mean()*100,uniformPct=chance.mean()*100,
                 chanceMeanGames=pool.mean()/26,ranges=[],handoff={})
    for lo,hi in [(0,0),(1,2),(3,5),(6,10),(11,20),(21,260)]:
        selected=(pool>=lo)&(pool<=hi)
        if not selected.any():continue
        summary['ranges'].append(dict(group=[lo,hi],n=int(selected.sum()),expectedUniformHits=chance[selected].sum(),
            hits={i:int(hit[selected,i].sum()) for i in [0,121,122,259,260,261]}))
    for i in [0,121,122,259,260,261,262,263]:
        grades=d['grades'][:,i]
        a=(grades[:,:5]>0).any(axis=-1)
        b=(grades[:,5:]>0).any(axis=-1)
        only=a&~b
        start=d['idx'][:,i,0] if i<=261 else None
        summary['handoff'][i]=dict(first=int(a.sum()),second=int(b.sum()),firstOnly=int(only.sum()),
            secondOnly=int((b&~a).sum()),both=int((a&b).sum()),total=int((a|b).sum()),
            startsFromFirst=int((start==0).sum()) if start is not None else None,
            startsFromLow=int((start>=220).sum()) if start is not None else None,
            exactComparisonWinOnly=int((hit[:,i]&~hit[:,0]).sum()),exactComparisonLossOnly=int((hit[:,0]&~hit[:,i]).sum()))
    bands=[0,160,220,260]
    summary['bandRates']=[(d['poolGrade'][:,lo:hi]>0).mean()*100 for lo,hi in zip(bands,bands[1:])]
    top=field['ranking'][:10]
    scores=hit.sum(axis=0)
    summary['top10']=[dict(i=i,hits=int(scores[i])) for i in top]
    summary['mainTop10BetterThanBase']=sum(int(scores[i]>scores[0]) for i in top)
    writej(label+'-diagnostics.json',summary)
    print(label,round(chance.mean()*100,3),round(chance[k].mean()*100,3),summary['mainTop10BetterThanBase'],summary['top10'],flush=True)
if __name__=='__main__':
    for arg in sys.argv[2:]:
        label,*tags=arg.split(':')
        for t in tags:wait_for(t)
        diagnose(label,tags)
