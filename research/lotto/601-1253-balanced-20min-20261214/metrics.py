from screen import HERE, DRAWS, WIN, BONUS, WORK, write_json
from compare import IDS
import gzip, json, hashlib, math, sys
import numpy as np

def merge(tags):
    chunks=[np.load(HERE/f'{tag}.npz') for tag in tags]
    for part in chunks:
        assert np.array_equal(chunks[0]['rounds'],part['rounds'])
        assert np.array_equal(chunks[0]['methods'],part['methods'])
    out={key:np.concatenate([a[key] for a in chunks]) for key in ['games','covered','stages','grades','panels']}
    out.update(methods=chunks[0]['methods'],rounds=chunks[0]['rounds'])
    return out

def check_prior(tags):
    history=[f'{r}:{",".join(map(str,row[1:7]))}:{row[7]}' for r,row in enumerate(DRAWS,start=1)]
    hashes={}
    seen=set()
    for tag in tags:
        records=json.loads(gzip.decompress((HERE/f'{tag}-inputs.json.gz').read_bytes()))
        for p,r,seed,h,sha in records:
            if r not in hashes:
                hashes[r]=hashlib.sha256('|'.join(reversed(history[:r-1])).encode()).hexdigest()
            assert hashes[r]==h and (p,r) not in seen
            seen.add((p,r))
    return len(seen)

def compare(dat,lead,refs,nboot=30000):
    hit=(dat['grades']>0).any(axis=-1)
    seeds,rounds,n=hit.shape
    ids=dat['methods'].tolist()
    rng=np.random.default_rng(20261214)
    diff=hit[:,:,ids.index(lead),None].astype(int)-hit[:,:,[ids.index(m) for m in refs]].astype(int)
    paired=diff.mean(axis=0)
    panel_diff=diff.sum(axis=1)
    indices=rng.integers(0,rounds,size=(nboot,rounds),dtype=np.int16)
    out={}
    for j,ref in enumerate(refs):
        series=paired[:,j]
        sm=100*series[indices].mean(axis=1)
        def ci(q):return np.quantile(sm,[q,1-q]).tolist()
        out[ref]=dict(deltaPP=100*series.mean(),ci95=ci(.025),simultaneous95=ci(.025/len(refs)),
                      onlyCandidate=int((diff[:,:,j]>0).sum()),onlyRef=int((diff[:,:,j]<0).sum()),
                      winsTiesLosses=[int((panel_diff[:,j]>0).sum()),int((panel_diff[:,j]==0).sum()),int((panel_diff[:,j]<0).sum())],
                      pairedByDrawStdPP=100*series.std(ddof=1))
    return out

def summarize(dat,with_windows=True):
    games=dat['games']
    p,r,n,_=games.shape
    assert len(set(dat['panels'].tolist()))==p and len(set(dat['rounds'].tolist()))==r
    assert np.all(np.bitwise_count(games)==6) and not (np.diff(np.sort(games,axis=-1),axis=-1)==0).any()
    grades=dat['grades']
    h=(grades>0).any(axis=-1)
    first=(grades[:,:,:,:5]>0).any(axis=-1)
    last=(grades[:,:,:,5:]>0).any(axis=-1)
    rowcount=p*r
    result=dict(batches=rowcount,draws=r,first=int(dat['rounds'][0]),last=int(dat['rounds'][-1]),
           seeds=dat['panels'].tolist(),models={},rawTopUniform=dat['stages'].sum(axis=(0,1)).tolist(),
           meanRawTopUniform=dat['stages'].sum(axis=-1).mean(axis=(0,1)).tolist(),
           sdRawTopUniform=dat['stages'].sum(axis=-1).std(axis=(0,1)).tolist())
    if with_windows and r==253: slices=[(0,100),(100,200),(200,253)]
    else: slices=[(0,r)]
    for j,key in enumerate(dat['methods'].tolist()):
        matches=np.bitwise_count(games[:,:,j]&WIN[dat['rounds']-1][None,:,None])
        assert np.array_equal(matches>=3,grades[:,:,j]>0)
        assert np.array_equal(matches==6,grades[:,:,j]==1)
        extra=(games[:,:,j]&BONUS[dat['rounds']-1][None,:,None])>0
        assert np.array_equal((matches==5)&extra,grades[:,:,j]==2)
        assert np.array_equal((matches==5)&~extra,grades[:,:,j]==3)
        games_j=games[:,:,j];total=int(h[:,:,j].sum())
        counts=[int((grades[:,:,j]==k).sum()) for k in range(1,6)]
        pairs=np.zeros((p,r),dtype=int)
        for t in range(1,10):
            shared=np.bitwise_count(games_j[:,:,t,None]&games_j[:,:,:t]).astype(int)
            pairs+=((shared*(shared-1))//2).sum(axis=-1)
        unique=np.bitwise_count(np.bitwise_or.reduce(games_j,axis=-1))
        exact=dat['covered'][:,:,j].astype(float)*100/math.comb(45,6)
        app=dat['covered'][:,:,0]
        result['models'][key]=dict(hits=total,hitPct=100*total/rowcount,grade1to5=counts,winningGames=sum(counts),
                  ticketPct=10*sum(counts)/rowcount,meanMatches=matches.mean(),first5hits=int(first[:,:,j].sum()),
                  secondOnly=int((last[:,:,j]&~first[:,:,j]).sum()),splitHits=[int(h[:,lo:hi,j].sum()) for lo,hi in slices],
                  seedHits=h[:,:,j].sum(axis=1).tolist(),meanUnique=unique.mean(),meanPairRepeat=pairs.mean(),
                  fairPct=exact.mean(),fairBetterThanApp=int((dat['covered'][:,:,j]>app).sum()),
                  fairWorseThanApp=int((dat['covered'][:,:,j]<app).sum()),
                  seedStdPP=100*h[:,:,j].mean(axis=1).std(ddof=1),
                  roundMeanSdPP=100*h[:,:,j].mean(axis=0).std(ddof=1))
    result['primaryVs']=compare(dat,128,[0,388,385])
    return result

def combine_stages(tags):
    parts=[np.load(HERE/f'{tag}-stages.npz') for tag in tags]
    out={}
    for j,m in enumerate(parts[0]['methods'].tolist()):
        g=np.concatenate([p['shortGrades'][:,:,j] for p in parts])
        ranks=np.concatenate([p['chosenRanks'][:,:,j] for p in parts])
        out[m]=dict(shortGrade1to5=g.sum(axis=(0,1)).tolist(),
                    shortlistHits=int((g.sum(axis=-1)>0).sum()),meanShortlistWinners=g.sum(axis=-1).mean(),
                    picked160_60_40=[int((ranks<=160).sum()),int(((ranks>160)&(ranks<=220)).sum()),int((ranks>220).sum())])
    return out

def analyze(tags,label):
    data=merge(tags)
    result=summarize(data)
    result['checkedInputs']=check_prior(tags)
    assert result['checkedInputs']==result['batches']
    result['stages']=combine_stages(tags)
    result['secondaryVsApp']={k:compare(data,k,[0],10000)[0] for k in [32,96,384,387]}
    print(label,result['batches'],[(k,result['models'][k]['hits']) for k in data['methods'].tolist()])
    write_json(label+'-summary.json',result)
if __name__=='__main__': analyze(sys.argv[3:],sys.argv[2])
