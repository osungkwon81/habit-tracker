from metrics import *
from statistics import mean
from itertools import groupby
def audit():
    truth,models=getdata()
    original=models['A']
    data=rows('replacement.csv')
    assert len(data)==344*6*3
    record=[]
    for d in data:
        for key,x in d.items():
            if key not in ['method','first']:d[key]=int(x)
        r,k,slot=d['round'],d['count'],d['slot']
        ref=original[r][:k];host=ref[slot-1]
        assert d['original']==best(ref,truth[r])
        freq=[d['p'+str(g)] for g in labels]
        assert sum(freq)+d['failed']==d['repeats']
        if d['first']!='-':
            assert d['first']!=host and d['first'][-4:]==host[-4:] and d['first'] not in ref
            test=ref[:];test[slot-1]=d['first']
            assert best(test,truth[r])==d['after']
            assert (d['original']>=4)==(d['after']>=4)
        d['freq']=freq
        record.append(d)
    out={}
    for k in [2,4]:
        out[k]={}
        for mode in ('old4','old5fallback','A5'):
            target=[x for x in record if x['method']==mode and x['count']==k]
            payload={}
            for label,(lo,hi) in [('all',(2,345)),('common',(4,345)),('later',(283,345))]:
                pool=[v for v in target if lo<=v['round']<=hi]
                assert len(pool)==(hi-lo+1)*k
                ok=[v for v in pool if sum(v['freq'])>0]
                assert len(ok)==len(set(x['round'] for x in ok))*k
                base=[sum(x['original']>=j for x in ok)/k for j in range(1,7)]
                totals=[sum(sum(v['freq'][j:])/sum(v['freq']) for v in ok)/k for j in range(1,7)]
                for j in range(5 if mode=='A5' else 4):assert base[j]==totals[j]
                details=[]
                for slot in range(1,k+1):
                    subset=[x for x in ok if x['slot']==slot]
                    vals=[sum(sum(v['freq'][j:])/sum(v['freq']) for v in subset) for j in range(1,7)]
                    details.append(vals)
                average=list(map(mean,zip(*details)))
                assert all(abs(a-b)<1e-8 for a,b in zip(average,totals))
                payload[label]=dict(valid=len(ok)//k,invalid=(len(pool)-len(ok))//k,base=base,cum=totals,detail=details,
                        alternatives=sum(x['eligible']==0 for x in pool),trials=sum(x['repeats']-x['failed'] for x in ok),
                        lostFirst=[x['round'] for x in ok if x['original']==6 and x['freq'][-1]==0],
                        newFirst=sum(x['freq'][6]/sum(x['freq']) for x in ok if x['original']<6)/k)
            out[k][mode]=payload
            print(k,mode,'rounds',payload['all']['valid'],'no choices',payload['common']['alternatives'],'same period',
                  [round(v,3) for v in payload['common']['cum']],'last',payload['later']['cum'][-1])
    print('all',sum(v['all']['trials'] for d in out.values() for v in d.values()))
    save('sales.json',out)
if __name__=='__main__':audit()
