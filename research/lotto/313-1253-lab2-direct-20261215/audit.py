from stats import *
from collections import Counter
def separate(ball,special,ticket):
    k=(ball&ticket).bit_count()
    if k==6:return 5
    if k==5:return 4 if special&ticket else 3
    if k>=3:return k-2
    return 0
def audit(work):
    checks=list(Path('.').glob('*-lock.json'))+[Path(f'{tag}.json') for tag in ('fixed','short','candidates','gate-pick')]
    for f in checks:validate(f)
    for f in Path('.').glob('*.sha256'):
        for row in f.read_text().splitlines():
            h,k=row.split(None,1);assert digest(k)==h,k
            if k.endswith('Pool.kt'):assert digest(work/Path(k).name)==h
    ids=read('candidates.json')['ids']
    last=min(read(f'{x}-done.json')['last'] for x in ('areas','score','upper','rolling','gate','extra'))
    out=[['구간','회차','시드 순번','원본 순번','원본 전반 6000 포함','현행 160','현행 48','현행 10','기존 7+3','무작위','사전 선별 8개','직행 2048개','공통번호 제한','신호 조합','가변 방식']]
    checksums=0;trials=0;selected=0;examined=0;visible=[]
    rec=[];partition=[];inds=[]
    for p in range(1,last+1):
        scores=scored(p);up=loadup(p)
        if p>=13:
            gate=gated(p)
            q=13 if p<=36 else 37 if p<=60 else 61
            with np.load(f'results/rolling-{q}.npz') as f:
                adaptive=f['ids'];names=f['names']
        a,b=interval(p)
        with np.load(f'results/area-{p:02d}.npz') as f:covered=f['picks']
        stage='탐색' if p<=6 else '선별' if p<=12 else '비교' if p<=36 else '추가'
        for e in getblocks(p):
            src,ix=rawidx(work,e)
            checksums+=2
            j=int(src['r'][0])-a
            m=np.take_along_axis(src['m'],src['src'],axis=1)
            left=counts(grade(m,src['r'])).astype(int)
            right=scores['raw'][j:j+len(src)].astype(int)-left
            assert (right>=0).all()
            partition.append(np.stack((left,right),axis=1))
            inds.extend((p,int(r)) for r in src['r'])
            assert np.array_equal(ix[:,ids],covered[j:j+len(src)])
            for n,row in enumerate(src):
                r=int(row['r']);t=r-a
                assert int(row['seed'])==int(scores['seed'][t])==((0x4449524543543235+p*0x1D2BA63)^(r*1000003))
                h,s=int(win[r-1]),int(bonus[r-1])
                def verify(picks,actual):
                    nonlocal examined
                    numbers=row['m'][picks].ravel().tolist()
                    v=np.fromiter((separate(h,s,g) for g in numbers),'u1',len(numbers)).reshape(-1,10)
                    assert np.array_equal(counts(v),actual)
                    examined+=len(numbers)
                verify(covered[t],scores['final'][t,ids])
                if n==0:
                    verify(ix[n],scores['final'][t])
                    verify(up['ix'][t],up['grades'][t])
                    if p>=13:verify(gate['ix'][t],gate['grades'][t])
                trials+=1
                spot=np.flatnonzero(row['m']==h)
                assert len(spot)==scores['raw'][t,4]<=1
                if not len(spot):continue
                k=int(spot[0]);has=(ix[n]==k).any(1)
                assert np.array_equal(has,scores['final'][t,:,4]>0)
                extra=(up['ix'][t]==k).any(1)
                assert np.array_equal(extra,up['grades'][t,:,4]>0)
                mixed=[];dynamic=[]
                if p>=13:
                    mixed=np.flatnonzero((gate['ix'][t]==k).any(1)).tolist()
                    assert mixed==np.flatnonzero(gate['grades'][t,:,4]).tolist()
                    dynamic=[str(names[i]) for i in range(4,len(names)) if extra[adaptive[t,i]]]
                main=[code(i) for i in ids[3:11] if has[i]]
                allhits=[code(i) for i in np.flatnonzero(has[:K])]
                out.append([stage,r,p,k+1,int(k in row['src']),int(k in row['app_a']),int(k in row['app_b']),*map(int,has[K:]),
                    ' '.join(main),' '.join(allhits),' '.join(ucode(i) for i in np.flatnonzero(extra)),' '.join(gname(i) for i in mixed),' '.join(dynamic)])
                if p>=13:rec.append([r,p,int(k in row['app_a']),int(k in row['app_b']),int(has[K]),len(main),len(allhits),int(extra.sum()),len(mixed),len(dynamic)])
    table('1등-경로',out)
    with Path('results/halves.npz').open('xb') as f:np.savez_compressed(f,rows=inds,grades=np.concatenate(partition))
    data=np.array(rec)
    report=dict(last=last,locks=len(checks),checksums=checksums,batches=trials,checked=examined,raw=len(data),unique=len(set(data[:,0])),
        initial=data[:,2].sum(),mid=data[:,3].sum(),app=data[:,4].sum(),fixed=data[:,5].sum(),direct=data[:,6].sum(),directBatches=int((data[:,6]>0).sum()),
        directRounds=len(set(data[data[:,6]>0,0])),uniqueAny=len(set(data[data[:,6:].sum(1)>0,0])),first24Rounds=len(set(data[(data[:,6]>0)&(data[:,1]<=36),0])),
        upper=data[:,7].sum(),gate=data[:,8].sum(),rolling=data[:,9].sum())
    save('audit.json',report);print(report)
if __name__=='__main__':audit(Path(sys.argv[1]))
