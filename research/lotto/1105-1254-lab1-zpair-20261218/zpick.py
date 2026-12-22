from zrules import *
from focus import focus
def waitfor(file,until):
 while not Path(file).exists():
    if time.time()>end-until:raise TimeoutError(str(file))
    time.sleep(1)
 return read(file)
def complete():
 main=waitfor('원본완료.json',200)['tags']
 for t in arms:
    if arms[t][0] or time.time()>end-242:break
    if t not in main:
        run(t)
        for i in range(2):runone(t,i)
        main.append(t)
 for t in main:waitfor(path(t,1).with_suffix('.json'),175)
 extra=waitfor('보완완료.json',175)['tags']
 return main+extra
def anchor(i):
 v=source(i)[1]['v'][:,:,7:9].astype('i8')
 q=np.diff(v,axis=1)
 return int((q.min(-1)>0).sum((0,1)).max()),int((q.max(-1)<0).sum((0,1)).min())
def runpick(tags):
 u,d=anchor(0)
 proof={str(k):sha(k) for k in ['등록.json','계획.md','zpick.py','sel/등록.json','보완계획.json','원본계획.json']}
 stats={};alias={};per={};sd={}
 rules=[k[0] for k in read('sel/등록.json')['rules']]
 for t in tags:
    ix,z=get(t,0);stats.update(z['metrics']);sd[t]=z['sd'];alias[t]=z['aliases']
    assert len(rules)==len(alias[t])
    for path0 in [path(t,0),path(t,0).with_suffix('.json')]:proof[str(path0)]=sha(path0)
 def gap(k):return min(stats[k]['delta'])
 def move(k):return min(stats[k]['rise']-u,d-stats[k]['fall'])
 def rank(k):return (int(stats[k]['both']),move(k),gap(k),stats[k]['avg'][1])
 def top(keys):
    good=[k for k in keys if gap(k)>=0]
    return max(good or keys,key=rank)
 def avg(keys):return max(keys,key=lambda k:(gap(k),*rank(k)))
 def near(keys):return max(keys,key=lambda k:(stats[k]['worst'],gap(k),*rank(k)))
 designs={t:(arms|focus)[t] for t in tags}
 keys=list(stats);pure=[k for k in keys if not designs[k[0]][0]];mix=[k for k in keys if designs[k[0]][0]]
 goals=dict(main=top(keys),maxgain=avg(keys),near=near(keys),pure=avg(pure),climb=top(pure))
 if mix:goals['mixed']=avg(mix)
 for t in tags:per[t]=avg(list(dict.fromkeys(alias[t])))
 fixed={k:rules.index(k[2:]) for k in base[1:]}
 for label in ('main','maxgain','pure'):fixed[label]=stats[goals[label]]['col']
 matched={label:{t:alias[t][col] for t in tags} for label,col in fixed.items()}
 chosen=list(dict.fromkeys([*goals.values(),*per.values(),*(k for group in matched.values() for k in group.values())]))
 counts=dict(trials=len(tags)*len(rules),local=len(stats),steady=sum(stats[k]['both'] for k in keys),avg=sum(gap(k)>=0 for k in keys),strict=sum(gap(k)>0 for k in keys),both=sum(move(k)>0 and gap(k)>0 for k in keys),perfect=sum(stats[k]['both'] and gap(k)>=0 for k in keys))
 save(out/'후보확정.json',dict(when=time.time(),base=base,anchor=[u,d],counts=counts,goals=goals,by=per,keys=chosen,stats={k:stats[k] for k in chosen},proof=proof,sd=sd,matched=matched,fixed=fixed,tags=tags,designs=designs))
 print(goals,counts,stats[goals['main']],int(time.time()),flush=True)
def plan():
 p=waitfor(out/'후보확정.json',105)
 for name,h in p['proof'].items():assert sha(name)==h
 return p
def games(i,p,keys):
 s,r=source(i);n=len(s)
 x=np.empty((n,150,len(keys)),typ);x[:,:,:3]=r[:,:,[0,7,8]]
 assert keys[:3]==base
 for t in dict.fromkeys(k[0] for k in keys[3:]):
    a=load(t,i)['options'];ix,z=get(t,i)
    for j,k in enumerate(keys):
        if j>=3 and t==k[0]:
            col=p['stats'][k]['col']
            x[:,:,j]=a[np.arange(n)[:,None],np.arange(150)[None,:],ix[:,:,col]-7]
 return s,x
if __name__=='__main__':runpick(complete())
