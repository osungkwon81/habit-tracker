from fair import *
REFS=[137,135,134,0,138]
MAIN=[0,21,89,113,128,129,130,131,132,133,134,135,136,137,138]
LABELS=['C260']+[f'M{i:03}' for i in range(1,129)]+[f'X{i}' for i in range(1,6)]+['C096','B032','후보 무작위','현행 균형형','앱 자동']
early=json.loads((HERE/'frozen.json').read_text())['temporal']
leader=json.loads((HERE/'rank32.json').read_text())['leader']
assert early==89 and leader==21 and len(LABELS)==139
def block(tag):
    start=time.time()
    while not (HERE/f'{tag}-fair.npy').exists():
        if time.time()-start>630:raise TimeoutError(tag)
        time.sleep(3)
    d,x,p,b,cards=fetch(tag)
    n=len(cards);assert n==1012
    grade=np.concatenate([d['grades'],x['grades'],b['grades'][:,[96,0,261,262,263]]],axis=1)
    fair=np.load(HERE/f'{tag}-fair.npy')
    assert (fair[:,113:134]>=fair[:,[0]]).all()
    assert np.array_equal(cards[:,0],p['group'][np.arange(n)[:,None],b['idx'][:,260]])
    assert np.array_equal(cards[:,21,:5],cards[:,134,:5])
    assert np.array_equal(cards[:,89,0],cards[:,134,0])
    hist=b['poolGrade']
    assert np.array_equal(results(cards,p['rounds']),grade)
    extra=[137,138]
    m=np.bitwise_count(cards&WIN[p['rounds']-1,None,None])
    common=np.zeros((n,len(MAIN),3),dtype='u1')
    selected=cards[:,MAIN]
    for j,r in enumerate([134,0,137]):
        common[:,:,j]=(selected[:,:,:,None]==cards[:,r,None,None,:]).sum(axis=(2,3))
    pairs=np.zeros((n,len(MAIN)),dtype='u2')
    for i in range(1,10):
        y=np.bitwise_count(selected[:,:,i,None]&selected[:,:,:i]).astype('i2')
        pairs+=((y*(y-1))//2).sum(axis=-1).astype('u2')
    return dict(grades=grade,fair=fair,match=m.sum(axis=2,dtype='u2'),poolHist=hist,shared=common,pairs=pairs,
        unique=np.bitwise_count(np.bitwise_or.reduce(cards,axis=2)),sim=np.concatenate([d['sim'],x['sim']],axis=1),
        rounds=p['rounds'],panels=p['panels'],caps=x['caps'],tested=x['count'])
def stack(tags):
    records=[block(t) for t in tags]
    out={k:np.concatenate([r[k] for r in records]) for k in records[0]}
    seq=out['rounds'].reshape(-1,253)
    assert np.all(seq==np.arange(1001,1254))
    assert len(np.unique(out['panels']))==4*len(tags)
    return out
def bootstrap(h,primary,refs=REFS):
    n=len(h)
    diffs=(h[:,primary,None].astype('i2')-h[:,refs].astype('i2')).reshape(-1,253,len(refs))
    d=diffs.mean(axis=0)
    weights=np.random.default_rng(2026121402).multinomial(253,np.full(253,1/253),size=30000)
    samples=(weights@d)*100/253
    out={}
    for k,i in enumerate(refs):
        def bounds(a):return np.quantile(samples[:,k],[a,1-a]).tolist()
        perSeed=diffs[:,:,k].sum(axis=1)
        out[LABELS[i]]=dict(pp=100*d[:,k].mean(),ci95=bounds(.025),simultaneous95=bounds(.025/len(refs)),
            win=int((diffs[:,:,k]>0).sum()),loss=int((diffs[:,:,k]<0).sum()),
            seedWTL=[int(f(perSeed,0).sum()) for f in [np.greater,np.equal,np.less]])
    return out
def totals(data,name):
    g=data['grades']
    h=(g>0).any(axis=2)
    first=(g[:,:,:5]>0).any(axis=2)
    eligible=(data['poolHist']>0).any(axis=1)
    assert not (h[:,:137]&~eligible[:,None]).any()
    n=len(g);tot=h.sum(axis=0)
    count=np.stack([(g==i).sum(axis=(0,2)) for i in range(5,0,-1)],axis=1)
    order=sorted(range(1,129),key=lambda i:(-int(tot[i]),-int(count[i,1:].sum()),i))
    fair=data['fair']
    blocks=h.reshape(-1,253,139)
    byseed=blocks.sum(axis=1)
    split=np.stack([blocks[:,a:b].sum(axis=(0,1)) for a,b in [(0,100),(100,200),(200,253)]],axis=-1)
    methods={}
    for i,key in enumerate(LABELS):
        delta=fair[:,i]-fair[:,0]
        row=dict(hits=int(tot[i]),pct=100*tot[i]/n,first=int(first[:,i].sum()),second=int(tot[i]-first[:,i].sum()),
            cond=100*tot[i]/eligible.sum() if i<137 else None,grade5to1=count[i].tolist(),winningTickets=int(count[i].sum()),
            winPerGamePct=10*count[i].sum()/n,meanMatched=data['match'][:,i].mean()/10,
            fairPct=fair[:,i].mean()/81450.6,vsC260pp=delta.mean()/81450.6,
            fairWTL=[int(f(delta,0).sum()) for f in [np.greater,np.equal,np.less]],
            unique=data['unique'][:,i].mean(),bySeed=byseed[:,i].tolist(),byWindow=split[i].tolist(),
            seedSDpp=100*byseed[:,i].std(ddof=1)/253)
        if i in MAIN:
            j=MAIN.index(i)
            row['meanOverlapWith096_260_app']=data['shared'][:,j].mean(axis=0).tolist()
            row['reusedPairs']=data['pairs'][:,j].mean()
        if i<134:row['simPct']=(data['sim'][:,i].mean(axis=0)/5.12).tolist()
        methods[key]=row
    info=dict(batches=n,seeds=np.unique(data['panels']).tolist(),draws=253,eligible=int(eligible.sum()),leader=LABELS[order[0]],
        rank=order,methods=methods,comp={LABELS[k]:bootstrap(h,k) for k in [21,89,128,131,132,133]},
        exchangeTruncatedFraction=(data['caps']>0).mean(),meanExamined=data['tested'].mean())
    if name in ['old32','new32','all64']:
        rng=np.random.default_rng(2026121403)
        diffs=(blocks[:,:,1:129].astype('i2')-blocks[:,:,[0]].astype('i2')).mean(axis=0)
        trial=rng.choice([-1.,1.],(20000,253))
        maximum=(trial@diffs).max(axis=1)/253
        obs=diffs.mean(axis=0).max()
        info['signMax']=dict(vsC260PP=obs*100,p=(int((maximum>=obs-1e-12).sum())+1)/20001)
    print(name,n,'eligible',info['eligible'],'leader',order[0],tot[order[0]],[(LABELS[k],int(tot[k]),round(methods[LABELS[k]]['fairPct'],4)) for k in [0,21,89,128,131,132,134,137,138]],flush=True)
    jsonwrite(name+'.json',info)
if __name__=='__main__':
    for item in sys.argv[2:]:
        name,*tags=item.split(':')
        if name=='old32':tags=OLD
        elif name=='all64':tags=OLD+[f'p{i}' for i in range(34,66,4)]
        elif name=='new32':tags=[f'p{i}' for i in range(34,66,4)]
        totals(stack(tags),name)
