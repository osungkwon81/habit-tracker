from metrics import *
def aggregate():
    count=int(rows('retail-progress.csv')[-1]['seeds'])
    assert count>0
    results={}
    for row in rows('retail.csv'):
        d={a:int(x) for a,x in row.items() if a not in ('policy','size','scenario')}
        k=int(row['size']);scenario=row['scenario'];policy=row['policy']
        expected=342*((count+15)//16 if scenario=='tenRefusals' else count)*(1 if scenario=='original' else k)
        assert d['calls']==expected
        assert not d['failed']
        if scenario=='original':
            assert d['calls']==d['sameAsIssued']
        else:assert d['retained4']+d['retained5']==d['calls']
        denom=d['calls']/342
        x=dict(trials=d['calls'],failed=d['failed'],retained=d['setsRetained']/(k*d['calls']),
               allSame=d['unchanged']/denom,kept5=d['retained5']/d['calls'],
               sameTiming=d['timingSame']/d['timingN'] if d['timingN'] else None,first=d['firstKept']/denom,
               cum=[d[f'g{label}']/denom for label in labels[1:]])
        if policy=='onlyA':
            if scenario=='original':
                assert x['allSame']==342 and x['retained']==1
            elif scenario in ('one','secondRefusal'):
                assert x['kept5']==1 and (k==2 or scenario!='one' or x['sameTiming']==1)
        if scenario=='original' or (scenario=='one' and k==4):
            print(k,policy,scenario,'sets',round(x['retained']*100,2),'same',round(x['allSame'],2),
                  '5',round(x['kept5']*100,2),'timing',round((x['sameTiming'] or 0)*100,2),
                  'kept',x['first'],'counts',[round(t,3) for t in x['cum']])
        results.setdefault(policy,{}).setdefault(k,{})[scenario]=x
    assert len(results)==3
    totals=sum(x['trials'] for a in results.values() for b in a.values() for x in b.values())
    print(count,'seeds',totals,'scenarios')
    save('retail-stats.json',dict(seeds=count,total=totals,result=results,when=utc()))
if __name__=='__main__':aggregate()
