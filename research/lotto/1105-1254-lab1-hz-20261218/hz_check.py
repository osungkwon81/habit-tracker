from hz_pick import *
def assess(p,i):
    prefix=['','추가'][i]
    report=read(out/(prefix+'요약.json'))
    grid=read(out/'전수집계.json');ledger=grid['records'][i]
    keys=base+p['keys']
    s,x=games(i,p,keys)
    num=np.loadtxt(cov/'draws.tsv',dtype='i8')[1104:1254]
    assert np.array_equal(num[:,0],np.arange(1105,1255))
    m=1<<(num[:,1:].astype('u8')-1);tr=m[:,:6].sum(-1)
    z=np.bitwise_count(x['g']&tr[None,:,None,None]);bonus=(x['g']&m[None,:,6,None,None])>0
    hit=z.max(-1)>=3;fixed=np.bitwise_count(s['anchor']&tr[None,:,None]).max(-1)>=3
    solo=hit&~fixed[:,:,None];combined=hit|fixed[:,:,None]
    singles=rows(out/(prefix+'단독회차.csv'));assert len(singles)==len(keys)*len(s)
    for k,seed,first,second,total,text in singles:
        v=solo[groups[i].index(int(seed)),:,keys.index(k)]
        ids=np.flatnonzero(v)+1105
        assert list(ids)==list(map(int,text.split()))
        assert list(map(int,[first,second,total]))==[v[-50:].sum(),v[-100:].sum(),v.sum()]
    for j,k in enumerate(keys):
        d=report['details'][k]
        for title,l,h in bands:
            a=d['bins'][title]
            assert [a['h'],a['b'],a['j']]==[hit[:,l:h,j].sum(),solo[:,l:h,j].sum(),combined[:,l:h,j].sum()]
            n=z[:,l:h,j];q=bonus[:,l:h,j]
            assert a['grades']==[(n==3).sum(),(n==4).sum(),((n==5)&~q).sum(),((n==5)&q).sum(),(n==6).sum()]
    data=out/(prefix+'전체설정.csv')
    assert sha(data)==ledger['sha']
    lines=rows(data);lookup={l[0]:l for l in lines}
    assert len(lines)==len(lookup)==12712
    assert all(v[3:]==lookup[v[2]][3:] for v in lines)
    assert all(lookup['H-'+code][2]==lookup['A-'+code][2] for code in params())
    b=np.asarray([v[10:16] for v in lines],float).reshape(len(lines),2,3)
    assert not (np.diff(b,axis=2).min((1,2))>0).any()
    retained=len({lookup[k][2] for k in grid['matched']})
    own=len({lookup[k][2] for k in ledger['passed']})
    if not i:
        up,down=p['anchor']
        def rank(v):
            return (min(int(v[7])-up,down-int(v[8])),min(map(float,v[5:7])),float(v[4]))
        best=max([v for v in lines if min(map(float,v[5:7]))>=0],key=rank)
        assert best[2]==p['goals']['main']
    for t in 'ABC':
        for seed in groups[i]:
            f=Path(f'runs/{t}/{seed}.bin');q=read(f.with_suffix('.json'))
            assert q['data']==sha(f) and q['grade']==sha(f.with_suffix('.raw'))
    return dict(mainEffect=own,matched=retained,solo=len(singles),checked=len(keys)*len(s)*150,grid=len(lines))
if __name__=='__main__':
    p=plan();r=[assess(p,i) for i in range(2)]
    print(r,flush=True);save(out/'검산.json',dict(time=time.time(),metrics=r,source=sha('hz_check.py')))
