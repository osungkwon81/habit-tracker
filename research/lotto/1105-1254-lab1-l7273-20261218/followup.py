from rank import *
from evaluate import grade,gettruth
from concurrent.futures import ThreadPoolExecutor
import io
FOCUS=['E-P7-21','A-P8-14','Z-K5-101','E-P7-04']
def check(part,plan):
    a,b=('','주') if part=='main' else ('추가','보조')
    base=read(result/(a+'요약.json'))['data']
    keys,h,rec,proof=compiled(plan['tags'],part)
    s,v,g=stages('E',part)
    x=s['x'];fixed=s['fixed'];n=len(x)
    labels0=codes+list(dict.fromkeys(plan['chosen'][k] for k in ['main','pareto','stable','combined','big','both']))
    gold=[keys.index(k) for k in labels0];target=[keys.index(k) for k in FOCUS]
    dest=result/'추가검산';anchorDir=result/'전수검산'
    previous=read(anchorDir/(part+'.json'))
    assert previous['methods']==labels0
    old={item['p']:item['sha'] for item in previous['checked']}
    def test(i):
        buf=io.StringIO();expected=[];total=0;refcount=0
        seed=int(s['seq'][i]);t0=time.time()
        assert sha(anchorDir/f'{seed}.csv')==old[seed]
        for t in range(150):
            seen={};fresh={}
            for j in gold+target:
                p=h[i,t,j];key=tuple(sorted(g[i,t,p].tolist()));y=v[i,t,p].tolist()
                if key in seen:assert seen[key]==y
                elif j in target:fresh[key]=y
                else:refcount+=1
                seen[key]=y
            if not fresh:continue
            a=int(fixed[i,t]);print(seed,t+1105,a,len(fresh),*x[i,t],file=buf)
            for j,(k,z) in enumerate(fresh.items()):
                print(*z,*k,file=buf);expected.append([seed,t+1105,j,a,*z]);total+=1
        assert refcount==next(item['checks'] for item in previous['checked'] if item['p']==seed)
        reply=subprocess.check_output([str(orig/'audit')],input=buf.getvalue(),text=True)
        assert [list(map(int,line.split(','))) for line in reply.splitlines()]==expected
        digest=hashlib.sha256(reply.encode()).hexdigest()
        save(dest/f'{seed}.json',dict(seed=seed,verified=total,reused=600-total,hash=digest))
        print('confirmed',seed,total,round(time.time()-t0,2),int(time.time()),flush=True)
        return total
    with ThreadPoolExecutor(max_workers=2) as pool:
        counts=list(pool.map(test,range(n)))
    save(dest/(part+'.json'),dict(focus=FOCUS,direct=sum(counts),sameAsPrior=n*600-sum(counts),source=sha('followup.py'),time=time.time()))
def diagnostics(part,plan):
    a='' if part=='main' else '추가'
    data=read(result/(a+'요약.json'))['data']
    keys,h,r,proof=compiled(plan['tags'],part)
    def screen(k):
        return all(data[k]['up']>data[b]['up'] and (np.array(data[k]['mean'])>data[b]['mean']).all() for b in ['L72','L73'])
    better=[k for k in r if r[k]['eligible'] and screen(k)]
    if not a:
        better.sort(key=lambda k:-data[k]['up'])
        assert better[0]==FOCUS[0]
    s,v,g=stages('E',part)
    n=len(s['seq']);fixed=s['fixed']
    x=s['x'];idx=np.arange(n)[:,None],np.arange(150)[None,:]
    truth=gettruth()
    miss=(grade(x.reshape(n,150,2,10),truth).sum((2,3))==0)
    baseline=grade(g[:,:,3:4],truth).sum((2,3))>0
    ups=(np.diff(v[:,:,3],axis=1)>0).all(-1)
    out={};extra={};rows=[];comps=[]
    for label in dict.fromkeys(codes+list(plan['chosen'].values())+FOCUS):
        p=h[:,:,keys.index(label)];ix=(*idx,p)
        z=v[ix];q=g[ix];diff=np.diff(z,axis=1)
        higher=(diff>0).all(-1)
        both=(z>v[:,:,3:5].max(2)).all(-1)
        same=(z==v[:,:,3]).all(-1)
        hits=(grade(q[:,:,None],truth).sum((2,3))>0)
        solo=miss&hits
        assert hits.sum()==data[label]['bins']['최근150']['h']
        assert solo.sum()==data[label]['bins']['최근150']['b']
        pos=(~baseline)&hits;neg=baseline&~hits
        gap=(z[:,:,1]-fixed)*100/N
        retained=(q[:,:,:,None]==g[:,:,3,None,:]).any(-1).sum(-1)
        gained=higher&~ups
        delta=(z-v[:,:,3]).mean((0,1))*100/N
        curve=(solo.astype(int)-(miss&baseline).astype(int)).mean(0)*100
        omit=(curve.sum()-curve)/149
        stats=dict(ownwin=pos.sum(),ownloss=neg.sum(),more=(miss&pos).sum(),lost=(miss&neg).sum(),new=gained.sum(),dropped=(ups&~higher).sum(),
            heldsame=same.sum(),tiny=(gained&(diff.min(-1)<815)).sum(),retain=np.bincount(retained.ravel(),minlength=11),delta=delta,
            both=both.sum(),positive=(curve>0).sum(),negative=(curve<0).sum(),lows=omit.min(),highs=omit.max(),
            rescued=((np.diff(fixed,axis=1)<0)&higher).sum(),addon=gap.mean(),simple=np.array([higher[:,:49].sum(),higher[:,50:99].sum(),higher[:,100:].sum()]))
        out[label]=stats
        if label in FOCUS:
            extra[label]={}
            for i,seed in enumerate(s['seq']):
                ls=(np.where(solo[i])[0]+1105).tolist()
                extra[label][str(seed)]=ls
                rows.append([label,seed,solo[i,100:].sum(),solo[i,50:].sum(),solo[i].sum(),miss[i].sum(),(~miss[i]|hits[i]).sum(),' '.join(map(str,ls))])
        comps.append([label,pos.sum(),neg.sum(),(miss&pos).sum(),(miss&neg).sum(),gained.sum(),(ups&~higher).sum(),stats['tiny'],*delta,*stats['simple']])
    write(a+'보조후보단독',[['방식','시드','최근50','최근100','최근150','고정실패','합산적중','단독회차목록']]+rows)
    write(a+'L72비교',[['방식','자체추가','자체소실','합산추가','합산소실','동반상승추가','동반상승소실','추가중0.01%p미만','자체차이%p','합산차이%p','초기49전환','중기49전환','최근49전환']]+comps)
    save(result/(a+'보조후보단독.json'),extra)
    save(result/(a+'증감.json'),dict(contenders=better,data=out))
    print(part,len(better),out[plan['chosen']['main']],flush=True)
if __name__=='__main__':
    plan=read(result/'선발확정.json')
    if sys.argv[1]=='audit':
        (result/'추가검산').mkdir()
        for part in ['main','extra']:
            while not (result/f'전수검산/{part}.json').exists():
                if time.time()>1797591050:raise TimeoutError(part)
                time.sleep(5)
            check(part,plan)
    else:
        for part in ['main','extra']:diagnostics(part,plan)
