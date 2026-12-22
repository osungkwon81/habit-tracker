from collect import HERE,PREV,WORK,writej,results,WIN,PANELS
from run import coverage_ids,controls
from pathlib import Path
import numpy as np
import json,sys,subprocess,time,hashlib,gzip
primary=json.loads((HERE/'primary.json').read_text())['primary']
frozen=[0,primary,257,258,259,260,261,262,263]
assert primary==121
def load_chunk(tag):
    data=np.load(HERE/f'{tag}-all.npz')
    pools=np.load(HERE/f'{tag}-pool.npz')
    return {k:data[k] for k in data.files}|{k:pools[k] for k in ['group','app','auto','ranks']}
def selections(d,ids):
    rows=np.arange(len(d['rounds']))[:,None]
    return np.stack([d['group'][rows,d['idx'][:,i]] if i<262 else d['app' if i==262 else 'auto'] for i in ids],axis=1)
def exact(games):
    masks=games.reshape(-1,10)
    payload=''.join('0 '+' '.join(map(str,x))+'\n' for x in masks)
    r=subprocess.run([WORK/'cover'],input=payload,capture_output=True,text=True,check=True)
    nums=np.array(r.stdout.split(),dtype='i4').reshape(games.shape[:-1])
    assert np.all((nums>0)&(nums<1941300))
    return nums
def calc_extra(tag,ids,label):
    start=time.time()
    out=HERE/f'{tag}-{label}.npz'
    assert not out.exists()
    d=load_chunk(tag)
    aa=selections(d,ids)
    assert np.array_equal(results(aa,d['rounds']),d['grades'][:,ids])
    nums=exact(aa)
    if label=='exact' and tag in ['p2','p6','p10','p14']:
        old=np.load(PREV/({'p2':'fresh1','p6':'fresh2','p10':'fresh3','p14':'stress1'}[tag]+'.npz'))
        for i,v in [(262,0),(263,388),(0,32)]:
            prior=old['covered'][:,:,old['methods'].tolist().index(v)].ravel()
            final=d['fair'][:,0] if i==0 else nums[:,ids.index(i)]
            assert np.array_equal(prior,final)
    with out.open('xb') as f:np.savez_compressed(f,ids=ids,fair=nums)
    print(tag,label,ids,len(nums),'verified',round(time.time()-start,2),flush=True)
def read_many(tags):
    ds=[load_chunk(t) for t in tags]
    assert all(np.array_equal(d['rounds'].reshape(4,-1),ds[0]['rounds'].reshape(4,-1)) for d in ds)
    r={k:np.concatenate([d[k] for d in ds]) for k in ds[0]}
    for d in ds:
        assert len(set(d['panels'].tolist()))==4
    assert len(set(r['panels'].tolist()))==4*len(tags)
    return r
def metrics_by_case(d):
    gr=d['grades']
    hits=(gr>0).any(axis=-1)
    counts=np.stack([(gr==v).sum(axis=(0,2)) for v in range(5,0,-1)],axis=-1)
    totals=hits.sum(axis=0)
    order=sorted(range(1,261),key=lambda x:(-int(totals[x]),-int(counts[x,1:].sum()),x))
    split=[(1001,1100),(1101,1200),(1201,1253)]
    pieces=np.stack([hits[(d['rounds']>=a)&(d['rounds']<=b)].sum(axis=0) for a,b in split],axis=1)
    byseed=hits.reshape(-1,253,264).sum(axis=1)
    eligible=(d['poolGrade']>0).any(axis=-1)
    assert not np.any(hits[:,:262]&~eligible[:,None])
    cases={}
    for i in range(264):
        diff=byseed[:,i]-byseed[:,0]
        cases[i]=dict(hits=int(totals[i]),pct=100*totals[i]/len(gr),cond=100*totals[i]/eligible.sum() if i<=261 else None,
            grade5to1=counts[i].tolist(),games=int(counts[i].sum()),split=pieces[i].tolist(),
            seedHits=byseed[:,i].tolist(),perSeedWTL=[int(f(diff,0).sum()) for f in [np.greater,np.equal,np.less]])
    return cases,order
def adjusted(d,lead):
    hits=(d['grades']>0).any(axis=-1).reshape(-1,253,264).astype('i2')
    delta=(hits[:,:,1:261]-hits[:,:,[0]]).mean(axis=0)
    rng=np.random.default_rng(2026121405)
    flip=rng.choice([-1.,1.],size=(20000,253))
    null=(flip@delta).max(axis=1)/253
    obs=delta[:,lead-1].mean()
    return dict(differencePP=obs*100,maxFlipP=(1+int((null>=obs-1.e-12).sum()))/20001,
                maxFlip95PP=100*np.quantile(null,.95))
def vs(d,idx,ref=(0,262,261,263)):
    h=(d['grades']>0).any(axis=-1).astype('i2').reshape(-1,253,d['grades'].shape[1])
    ds=h[:,:,idx,None]-h[:,:,list(ref)]
    base=ds.mean(axis=0)
    rng=np.random.default_rng(20261214)
    weights=rng.multinomial(253,np.full(253,1/253),size=30000)
    reps=(weights@base)*100/253
    out={}
    for j,r in enumerate(ref):
        sample=reps[:,j]
        percent=lambda q:np.quantile(sample,[q,1-q]).tolist()
        out[r]=dict(diffPP=100*base[:,j].mean(),ci95=percent(.025),corrected95=percent(.025/len(ref)),
                leadOnly=int((ds[:,:,j]>0).sum()),refOnly=int((ds[:,:,j]<0).sum()))
    return out
def select_leader():
    tags=['p2','p6','p10']
    data=read_many(tags)
    stats,ranking=metrics_by_case(data)
    lead=ranking[0]
    fingerprints=[hashlib.sha256(np.sort(data['idx'][:,i],axis=1).tobytes()).digest() for i in range(261)]
    summary=dict(leader=lead,ranking=ranking,distinct=len(set(fingerprints)),max=adjusted(data,lead),nBetter=sum(stats[i]['hits']>stats[0]['hits'] for i in ranking),tied=sum(stats[i]['hits']==stats[0]['hits'] for i in ranking))
    writej('field.json',summary)
    print('Observed primary and empirical',primary,lead,'top',[(i,stats[i]['hits']) for i in ranking[:6]],'reference',stats[0]['hits'],summary['distinct'],summary['max'],flush=True)
def pct(nums):
    return nums.mean()*100/8145060
def more(tag,leader):
    if leader not in frozen:calc_extra(tag,[leader],'leader')
def analyze(tags,label,leader):
    t=time.time()
    d=read_many(tags)
    stats,ranking=metrics_by_case(d)
    ids=sorted(set(frozen+[leader]))
    cov={m:d['fair'][:,j] for j,m in enumerate(coverage_ids)}
    for suffix in ['exact','leader']:
        if suffix=='leader' and leader in frozen:continue
        parts=[np.load(HERE/f'{tag}-{suffix}.npz') for tag in tags]
        for j,i in enumerate(parts[0]['ids'].tolist()):
            cov[i]=np.concatenate([p['fair'][:,j] for p in parts])
    chosen=selections(d,ids)
    assert np.array_equal(results(chosen,d['rounds']),d['grades'][:,ids])
    n=len(chosen)
    eligible=(d['poolGrade']>0).any(axis=-1)
    summary=dict(total=n,panels=np.unique(d['panels']).tolist(),draws=253,eligible=int(eligible.sum()),
                 inPool5to1=[int((d['poolGrade']==i).sum()) for i in range(5,0,-1)],primary=primary,exploratory=leader,
                 matches={},comparisons={},methods=stats)
    for j,i in enumerate(ids):
        g=chosen[:,j]
        same=np.equal(g[:,:,None],chosen[:,0,None,:]).sum(axis=(1,2))
        hit=d['grades'][:,i]>0
        first=hit[:,:5].any(axis=1)
        sharedPairs=np.zeros(n,dtype='i4')
        for k in range(1,10):
            p=np.bitwise_count(g[:,k,None]&g[:,:k]).astype(int)
            sharedPairs+=((p*(p-1))//2).sum(axis=-1)
        counts=hit.sum(axis=1)
        fair=cov[i]
        idx=d['idx'][:,i] if i<262 else None
        distribution=[int((idx<160).sum()),int(((idx>=160)&(idx<220)).sum()),int((idx>=220).sum())] if idx is not None else None
        summary['matches'][i]=dict(first5=int(first.sum()),after5=int((~first&hit[:,5:].any(axis=1)).sum()),
                 fairPct=pct(fair),fairVsBasePP=pct(fair.astype(float)-cov[0]),fairVsAppPP=pct(fair.astype(float)-cov[262]),
                 fairVsBaseWTL=[int(op(fair,cov[0]).sum()) for op in [np.greater,np.equal,np.less]],
                 fairVsAppWTL=[int(op(fair,cov[262]).sum()) for op in [np.greater,np.equal,np.less]],
                 diffPPquantiles=np.quantile((fair.astype(float)-cov[0])*100/8145060,[0,.1,.5,.9,1]).tolist(),
                 meanShared=same.mean(),meanUnique=np.bitwise_count(np.bitwise_or.reduce(g,axis=1)).mean(),
                 pairReuse=sharedPairs.mean(),meanMatches=np.bitwise_count(g&WIN[d['rounds']-1,None]).mean(),
                 ticketWinPct=hit.mean()*100,hitHistogram=np.bincount(counts,minlength=11).tolist(),band=distribution,
                 seedSD=hit.any(axis=1).reshape(-1,253).mean(axis=1).std(ddof=1)*100)
        if i in (leader,primary,260,259,0):
            summary['comparisons'][i]=vs(d,i)
    print(label,n,int(eligible.sum()),[(i,stats[i]['hits'],round(summary['matches'][i]['fairPct'],3)) for i in ids],round(time.time()-t,1),flush=True)
    writej(label+'-metrics.json',summary)
def wait_for(tag):
    start=time.time()
    while not (HERE/f'{tag}-all.npz').exists():
        if time.time()-start>600:raise TimeoutError(tag)
        time.sleep(3)
def leader_id():
    return json.loads((HERE/'field.json').read_text())['leader']
def main():
    tasks=sys.argv[2:]
    for key in tasks:
        if key.startswith('base:'):
            tag=key[5:]
            wait_for(tag)
            calc_extra(tag,[primary,261,262,263],'exact')
        elif key=='lead':select_leader()
        elif key.startswith('lead:'):
            tag=key[5:]
            wait_for(tag)
            more(tag,leader_id())
        elif key.startswith('part:'):
            tag=key[5:];d=load_chunk(tag)
            print('Partial',tag,'eligible',int((d['poolGrade']>0).any(axis=1).sum()),[(i,int((d['grades'][:,i]>0).any(axis=-1).sum())) for i in frozen],flush=True)
        else:
            label,*tags=key.split(':')
            analyze(tags,label,leader_id())
if __name__=='__main__':main()
