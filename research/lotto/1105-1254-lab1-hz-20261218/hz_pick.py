from hz_rules import *
def run():
    v=source(0)[1]['v'][:,:,6].astype('i8')
    q=np.diff(v,axis=1);u=int((q.min(-1)>0).sum());d=int((q.max(-1)<0).sum())
    stats={};proof={};by={};sd={}
    for t in tags:
        ix,z=get(t,0);stats.update(z['metrics']);sd[t]=z['sd']
        for name in [path(t,0),path(t,0).with_suffix('.json')]:proof[str(name)]=sha(name)
    def gap(k):return min(stats[k]['delta'])
    def move(k):return min(stats[k]['rise']-u,d-stats[k]['fall'])
    def rank(k):return (stats[k]['both'],move(k),gap(k),stats[k]['avg'][1])
    keys=list(stats)
    pos=[k for k in keys if gap(k)>=0]
    use=pos or keys
    goals=dict(main=max(use,key=rank),maxgain=max(keys,key=lambda k:(gap(k),move(k))),near=max(use,key=lambda k:(stats[k]['worst'],rank(k))),least=max(use,key=lambda k:(-stats[k]['fall'],gap(k))),transfer=max((k for k in keys if k[0]=='H' and stats[k]['col']<298),key=lambda k:(gap(k),rank(k))))
    exact=[k for k in keys if stats[k]['both']]
    if exact:goals['strict']=max(exact,key=lambda k:(gap(k),move(k)))
    for t in tags:
        al=[k for k in keys if k[0]==t];by[t]=max(al,key=lambda k:(gap(k)>=0,rank(k)))
    selected=list(dict.fromkeys([*goals.values(),*by.values()]))
    for k in [goals['main'],goals['maxgain']]:
        for t in tags:selected.append(get(t,0)[1]['aliases'][stats[k]['col']])
    selected=list(dict.fromkeys(selected))
    n=dict(trials=len(tags)*len(params()),local=len(stats),steady=len(exact),avg=len(pos),strict=sum(gap(k)>0 for k in keys),both=sum(move(k)>0 and gap(k)>0 for k in keys),perfect=sum(stats[k]['both'] for k in pos))
    for name in ['등록.json','계획.md','hz_pick.py','sel/등록.json']:proof[name]=sha(name)
    print(goals,n,stats[goals['main']],int(time.time()),flush=True)
    save(out/'후보확정.json',dict(when=time.time(),base=base,anchor=[u,d],counts=n,goals=goals,by=by,keys=selected,stats={k:stats[k] for k in selected},proof=proof,sd=sd))
def plan():
    while not (out/'후보확정.json').exists():
        if time.time()>end-80:raise TimeoutError('selection')
        time.sleep(2)
    p=read(out/'후보확정.json')
    for name,h in p['proof'].items():assert sha(name)==h
    return p
def games(i,p,keys):
    s,r=source(i);n=len(s)
    x=np.empty((n,150,len(keys)),typ)
    x[:,:,:3]=r[:,:,[0,5,6]]
    assert keys[:3]==base
    for t in dict.fromkeys(k[0] for k in keys[3:]):
        while not path(t,i).with_suffix('.json').exists():
            if time.time()>end-45:raise TimeoutError(t)
            time.sleep(2)
        a=load(t,i)['options'];ix,z=get(t,i)
        for j,k in enumerate(keys):
            if j>=3 and t==k[0]:
                col=p['stats'][k]['col']
                x[:,:,j]=a[np.arange(n)[:,None],np.arange(150)[None,:],ix[:,:,col]-7]
    return s,x
if __name__=='__main__':
    while not all(path(t,0).with_suffix('.json').exists() for t in tags):
        if time.time()>end-80:raise TimeoutError('rules')
        time.sleep(3)
    run()
