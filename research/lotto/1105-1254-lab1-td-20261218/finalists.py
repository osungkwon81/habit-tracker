from reserve import *
def slopes(i):
    r=source(i)[1]['v'][:,:,2].astype('i8');d=np.diff(r,axis=1)
    return int((d.min(-1)>0).sum()),int((d.max(-1)<0).sum())
def choose():
    check()
    proof={str(f):sha(f) for f in ['등록.json','실험계획.md','보완설계.md','selection/등록.json','selection/보완.json','finalists.py']}
    for suffix in ['.json','.bin']:
        for t in alltags:
            f=sel(t,0).with_suffix(suffix)
            proof[str(f)]=sha(f)
    stats={};sd={};labels={};n=0
    for t in alltags:
        ix,r=getsel(t,0);sd[t]=r['sd'];stats.update(r['unique'])
        assert len(r['alias'])==len(rulesFor(t))
        n+=len(r['alias'])
        labels[t]=r['alias']
    up,down=slopes(0);assert (up,down)==(3991,1293)
    def edge(k):return min(stats[k]['rise']-up,down-stats[k]['fall'])
    def gain(k):return min(stats[k]['delta'])
    def near(k):return stats[k]['minStep']
    def eligible(k):return 10<=sd[k[0]]<=60
    def rank(k):return (stats[k]['both'],gain(k),edge(k),stats[k]['avg'][1])
    def climb(k):return (edge(k),gain(k),stats[k]['avg'][1])
    candidates=[k for k in stats if eligible(k)]
    held=[k for k in candidates if gain(k)>=-1e-12]
    passes=[k for k in held if gain(k)>1e-12]
    assert passes
    total=150*len(groups[0])
    def go(f,keys=passes):
        return max(keys,key=f) if keys else None
    goals=dict(main=go(rank),safest=go(lambda k:(-stats[k]['fall'],*rank(k))),trend=go(climb),closest=go(lambda k:(near(k),*rank(k))),
               both=go(rank,[k for k in passes if edge(k)>0]),guardP=go(rank,[k for k in passes if stats[k]['p']==total]),
               guardD=go(rank,[k for k in passes if stats[k]['d']==total]),guardX=go(rank,[k for k in passes if stats[k]['x']==total]),
               bestStep=go(lambda k:(near(k),*rank(k)),candidates),bestNoFallback=go(rank,[k for k in candidates if k[0] in 'EF']),
               fixedP=go(lambda k:(-stats[k]['fall'],*rank(k)),[k for k in candidates if stats[k]['p']==total]))
    goals={k:v for k,v in goals.items() if v}
    by={t:go(lambda k:(gain(k)>0,*rank(k)),[k for k in stats if k[0]==t]) for t in alltags}
    counts=dict(total=n,localUnique=len(stats),medium=len(candidates),both=len(passes),temporal=sum(x['both'] for x in stats.values()),allCriteria=sum(stats[k]['both'] for k in passes),riseFall=sum(edge(k)>0 for k in passes))
    keys=list(dict.fromkeys([*goals.values(),*by.values()]))
    matched={}
    primary=goals['main'];idx=stats[primary]['j']
    for t in alltags:
        if (t in names)==(primary[0] in names):matched[t]=labels[t][idx]
    keys=list(dict.fromkeys([*keys,*matched.values()]))
    decision=dict(when=time.time(),anchors=baseline,tags=alltags,goals=goals,by=by,match=matched,counts=counts,deviation=sd,keys=keys,stats={k:stats[k] for k in keys},proof=proof)
    print(counts,goals,stats[primary],int(time.time()),flush=True)
    save(out/'후보확정.json',decision)
def keylist(plan):return baseline+plan['keys']
def freezeplan():
    f=out/'후보확정.json'
    while not f.exists():
        if time.time()>end-150:raise TimeoutError('finalists')
        time.sleep(4)
    p=read(f)
    for f,h in p['proof'].items():assert sha(f)==h,f
    return p
def games(i,keys):
    s,ref=source(i);n=len(s)
    data=np.empty((n,150,len(keys)),typ)
    data[:,:,:4]=ref
    assert keys[:4]==baseline
    for t in dict.fromkeys(k[0] for k in keys[4:]):
        sourceTag=origin(t);opt=loadset(sourceTag,i)['options'];ix,meta=getsel(t,i)
        names0=[p[0] for p in rulesFor(t)]
        for j,k in enumerate(keys):
            if j>=4 and k[0]==t:
                col=names0.index(k[2:])
                assert meta['unique'][meta['alias'][col]]['seq']==hashlib.sha256(ix[:,:,col].tobytes()).hexdigest()
                data[:,:,j]=opt[np.arange(n)[:,None],np.arange(150)[None,:],ix[:,:,col]-5]
    assert data['v'].min()>0
    return s,data
if __name__=='__main__':
    while not all(sel(t,0).with_suffix('.json').exists() for t in alltags):
        if time.time()>end-220:raise TimeoutError("selection")
        time.sleep(4)
    choose()
