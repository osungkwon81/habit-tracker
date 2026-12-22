from extra_rules import *
def ecounts(i):
    z=initial(i)['v'][:,:,4]
    t=np.diff(z,axis=1)
    return int((t>0).all(-1).sum()),int((t<0).all(-1).sum())
def leader(tags):
    ref=initial(0)['v'];qty=len(ref)*150
    up,down=ecounts(0)
    std={};stats={};preserve={}
    for t in tags:
        for i in range(2):
            for suff in ['.sel','.json']:
                f=file(t,i)+suff;preserve[f]=sha(f)
        _,v=readset(t,0)
        std[t]=v['dev'];stats.update(v['rows'])
    def key(k):
        a=stats[k]
        return (a['short'],min(a['up']-up,down-a['down']),min(a['delta']),a['delta'][1],-std[k[0]])
    def value(k):
        a=stats[k];return (min(a['delta']),a['delta'][1],*key(k))
    def possible(k):return min(stats[k]['delta'])>0 and std[k[0]]<summary0
    def chrono(k):return stats[k]['up']>up and stats[k]['down']<down
    summary0=summary()['raw']['Y']['theory']
    ok=[k for k in stats if possible(k)]
    full=[k for k in ok if stats[k]['x1']==qty]
    shift=[k for k in full if chrono(k)];soft=[k for k in ok if chrono(k)]
    enforce=[k for k in ok if stats[k]['ncheck']==qty]
    assert ok and full and shift and soft
    best=max(shift,key=key)
    by={t:max((k for k in stats if k[0]==t),key=lambda k:(k in filtered,possible(k),key(k))) for t,filtered in [(t,set(k for k in shift if k[0]==t)) for t in tags]}
    goals=dict(main=best,highest=max(ok,key=value),protected=max(full,key=value),fall=max(full,key=lambda k:(-stats[k]['down'],key(k))),relaxed=max(soft,key=key),step=max(shift,key=lambda k:(stats[k]['up'],key(k))),closest=max(shift,key=lambda k:(stats[k]['slope'],key(k))),baseline=by['N'])
    if enforce:goals['nGuard']=max(enforce,key=key)
    goals['sameRule']='N'+best[1:]
    desc=list(dict.fromkeys([*goals.values(),*by.values()]))
    counts=dict(all=len(stats),mean=len(ok),noLoss=len(full),joint=len(shift),relaxed=len(soft),nGuard=len(enforce),steady=sum(int(v['short']) for v in stats.values()),perfect=sum(int(stats[k]['short']) for k in shift))
    proof=['extra_pick.py','연장계획.md',ext/'입력.json',ext/'규칙등록.json','1차검증기록.json']
    preserve.update({str(x):sha(x) for x in proof})
    save(ext/'후보확정.json',dict(time=time.time(),tags=tags,anchors=[up,down],base=models,sd=std,goals=goals,bySource=by,stats={k:stats[k] for k in desc},counts=counts,evidence=preserve,applied=False))
    print(counts,goals,stats[best],time.time(),flush=True)
def waitExt():
    while not (ext/'후보확정.json').exists():
        if time.time()>1797599450:raise TimeoutError('extension')
        time.sleep(3)
    plan=read(ext/'후보확정.json')
    for n,h in plan['evidence'].items():assert sha(n)==h,n
    return plan
def finalists(p):
    return models+list(p['stats'])
def getnew(keys,i):
    s,_=source(i);n=len(s)
    a=np.empty((n,150,len(keys)),typ)
    a[:,:,:8]=initial(i)
    for t in dict.fromkeys(k[0] for k in keys[8:]):
        ix,conf=readset(t,i);v=load(t,i)['options'];labels=list(conf['rows'])
        for j,k in enumerate(keys):
            if j>=8 and k[0]==t:a[:,:,j]=v[np.arange(n)[:,None],np.arange(150)[None,:],ix[:,:,labels.index(k)]]
    assert (a['v']>0).all()
    return s,a
if __name__=='__main__':
    while not all(Path(file(t,1)+'.json').exists() for t in menu):
        if time.time()>1797599430:raise TimeoutError('rule stage')
        time.sleep(3)
    leader(menu)
