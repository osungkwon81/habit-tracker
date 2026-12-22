from menus import *
from fronts import frontierRules,pastRules
result=Path('결과')
def compiled(tags,part):
    assert list(tags)==list(order(tags[-1]))
    grids={};labels_all=[];bins=[];proof={}
    for tag in tags+'ZY':
        pre=str(prefix_for(tag,part))
        f=pre+'.json';proof[f]=sha(f);r=read(f)
        for fn,h in r['hashes'].items():assert sha(fn)==h,fn
        data=r['data']
        grids.update(data)
        assert list(data)==(frontierRules()[0] if tag=='Z' else pastRules()[0] if tag=='Y' else labels(tag)[0])
        labels_all+=list(data)
        n=len(groups[int(part=='extra')]);k=len(data)
        bins.append(np.fromfile(pre+'.pick','u1').reshape(n,150,k))
    h=np.concatenate([np.broadcast_to(np.arange(5,dtype='u1'),(n,150,5)),*bins],axis=2)
    return codes+labels_all,h,grids,proof
def priority(name,d):
    return [d[name][k] for k in ['trend','up','held','joint','own']]
def decision(tags):
    keys,h,d,proof=compiled(tags,'main')
    def best(criterion,rule=lambda z:z['eligible']):
        return max([a for a in d if rule(d[a])],key=lambda a:criterion(a))
    r=dict(main=best(lambda k:priority(k,d)),
           stable=best(lambda k:[d[k]['held'],*priority(k,d)]),
           combined=best(lambda k:[d[k]['joint'],d[k]['own']]),
           own=best(lambda k:[d[k]['own'],d[k]['joint']]),
           unrestricted=best(lambda k:d[k]['up'],lambda a:True))
    r['pareto']=max([k for k in d if k.startswith(('Z-P','Z-D')) and d[k]['eligible']],key=lambda k:priority(k,d))
    for t in tags+'ZY':r[t]=max([k for k in d if k.startswith(t+'-') and d[k]['eligible']],key=lambda k:priority(k,d))
    s,v,_=stages(tags[-1],'main')
    ii=np.arange(len(v))[:,None,None];jj=np.arange(150)[None,:,None]
    totals=[];counts01=[]
    for i in range(5,len(keys),50):
        m=v[ii,jj,h[:,:,i:i+50]]
        totals.extend((m>v[:,:,3:5].max(2,keepdims=True)).all(-1).sum((0,1)))
        counts01.extend((np.diff(m,axis=1)>=815).all(-1).sum((0,1)))
    for label,values in [('big',counts01),('both',totals)]:
        ix=max([i for i,k in enumerate(keys[5:]) if d[k]['eligible']],key=lambda i:[int(values[i]),*priority(keys[5+i],d)])
        r[label]=keys[5+ix]
    counts=dict(total=len(d),qualified=sum(a['eligible'] for a in d.values()),
                trend=sum(a['trend'] for a in d.values()),both=sum(a['eligible'] and a['trend'] for a in d.values()))
    plan=dict(tags=tags,time=time.time(),chosen=r,counts=counts,source=proof,hashes={f:sha(f) for f in ['rank.py','실험계획.md','선택기준.md','selector.cpp']})
    save('결과/선발확정.json',plan)
    print(plan['counts'],r,d[r['main']],flush=True)
if __name__=='__main__':decision(sys.argv[1])
