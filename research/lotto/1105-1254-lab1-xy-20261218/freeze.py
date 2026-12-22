from test_rules import *
def getplan():
    v=read(out/'후보확정.json')
    for path,h in v['proof'].items():assert sha(path)==h,path
    return v
def capture(selection):
    ref=base+list(dict.fromkeys([*selection['chosen'].values(),*selection['byTemplate'].values()]))
    return ref
def primarySet(v):return base+list(dict.fromkeys(v['chosen'][k] for k in ['main','safe','x10','high','rising','closest','compact','consistent','learn','joint']))
def cards(keys,i):
    s,r=source(i)
    n=len(s);z=np.empty((n,150,len(keys)),typ);z[:,:,:4]=r[:,:,:4]
    for t in dict.fromkeys(k[0] for k in keys[4:]):
        idx,meta=grids(t,i);arr=load(t,i)['options'];labels=list(meta['rows'])
        for j,k in enumerate(keys):
            if j>=4 and k[0]==t:z[:,:,j]=arr[np.arange(n)[:,None],np.arange(150)[None,:],idx[:,:,labels.index(k)]]
    assert (z['v']>0).all()
    return s,z
def register(tags):
    total=71*150
    allrows={};dev={};proof={}
    for tag in tags:
        for i in [0,1]:
            for name in ['.json','.sel']:proof[code(tag,i)+name]=sha(code(tag,i)+name)
        _,meta=grids(tag,0)
        dev[tag]=meta['sd'];allrows.update(meta['rows'])
    def valid(k):
        return dev[k[0]]<dev['Y'] and min(allrows[k]['delta'])>0
    good=[k for k in allrows if valid(k)]
    assert good
    def key(k):
        r=allrows[k]
        return (r['trend'],min(r['delta']),r['delta'][1],r['up'],-dev[k[0]])
    def restricted(metric):
        return max((k for k in good if allrows[k][metric]==total),key=key)
    def both(k):return min(allrows[k]['delta'])
    def tie(k):return (allrows[k]['up'],allrows[k]['held'],key(k))
    def band(k):return (allrows[k]['minSlope'],key(k))
    champ=max(good,key=key)
    safe=restricted('x1')
    chosen=dict(main=champ,safe=safe,x10=restricted('x10'),
        high=max(good,key=lambda k:(allrows[k]['delta'][0],key(k))),
        joint=max(good,key=lambda k:(allrows[k]['delta'][1],key(k))),
        rising=max(good,key=tie),closest=max(good,key=band),
        compact=max(good,key=lambda k:(-dev[k[0]],key(k))),
        consistent=max(good,key=lambda k:(allrows[k]['x1strict'],key(k))),
        learn=max((k for k in good if k.startswith('K-')),key=key))
    by={t:max((k for k in allrows if k[0]==t),key=key) for t in tags}
    wins=[k for k in good if allrows[k]['trend']]
    proof.update({str(f):sha(f) for f in ['실험계획.md','등록.json','시간조건.md','freeze.py',store/'plan.json',pool/'검증기록.json','state/main.json','state/extra.json']})
    evidence=dict(time=time.time(),reference=base,oldMeta=sha(pool/'결과/후보보존.json'),tags=tags,counts=dict(all=len(allrows),both=len(good),steady=sum(int(r['trend']) for r in allrows.values()),steadyBoth=len(wins),guard=sum(allrows[k]['x1']==total for k in good)),chosen=chosen,byTemplate=by,dev=dev,proof=proof,oldRecord=str(pool),applied=False)
    evidence['metrics']={k:allrows[k] for k in capture(evidence)[4:]}
    save(out/'후보확정.json',evidence)
    print(evidence['counts'],chosen,by,time.time(),flush=True)
def wait_for(tags):
    while not all(Path(code(t,1)+'.json').exists() for t in tags):
        if time.time()>1797598200:raise TimeoutError(tags)
        time.sleep(3)
if __name__=='__main__':
    wait_for(names)
    register(names)
