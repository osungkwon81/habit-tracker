from confirm import *
from report import read_summary,key_ids
def paired(label,ids,grades,old,auto):
    allG=np.concatenate([grades,old[:,None,:],auto[:,None,:]],axis=1)
    n=len(grades);k=len(ids)
    labels=[names[j] for j in ids]+['현행 균형형','앱 균등 자동']
    h=(allG>0).any(-1)
    assert n%253==0
    rates=h.reshape(-1,253,k+2).mean(0)*100
    trials=840000
    boot=np.empty((trials,k+2),'f4')
    rng=np.random.default_rng(26015003)
    for s in range(0,trials,2000):
        ix=rng.integers(0,253,(2000,253))+np.arange(2000)[:,None]*253
        w=np.bincount(ix.ravel(),minlength=506000).reshape(2000,253)
        boot[s:s+2000]=w@rates/253
    records=[]
    for j,name in enumerate(labels):
        for a in [0,k]:
            if a==j:continue
            q=np.quantile(boot[:,j]-boot[:,a],[.025,.975,.025/1008,1-.025/1008])
            lone=(h[:,j]&~h[:,a]).sum()
            other=(h[:,a]&~h[:,j]).sum()
            delta=h[:,j].reshape(-1,253).sum(1)-h[:,a].reshape(-1,253).sum(1)
            records.append([label,name,labels[a],*np.round([(lone-other)*100/n,*q],6),lone,other,(delta>0).sum(),(delta==0).sum(),(delta<0).sum()])
    rows(label+'-구간',[['구간','방식','기준','차이%p','하한95','상한95','보정하한','보정상한','방식만 당첨','기준만 당첨','우세시드','동률시드','열세시드'],*records])
def sensitivity(label,ids,grades,app,auto,stages,raw,seeds):
    def any_prob(u,n):
        f=u.sum(-1).astype(float)
        return 1-np.prod(1-f[...,None]/(n-np.arange(10)),axis=-1)
    raw_expected=any_prob(raw,12000)
    control=any_prob(stages,260)
    h=(grades>0).any(-1)
    out=[];rawout=[]
    for q,j in enumerate(ids):
        correct=stages[:,q,:].sum(0)
        got=num(grades[:,q]).sum(0)
        ratio=correct.sum()/len(h)
        assert np.all(got<=correct)
        out.append([names[j],*np.round([ratio,100*(stages[:,q].sum(-1)>0).mean(),100*raw_expected.mean(),100*control[:,q].mean(),100*h[:,q].mean(),100*(h[:,q].mean()-control[:,q].mean()),100*got.sum()/correct.sum()],6),*correct.tolist(),*got.tolist()])
    mixture=np.concatenate([grades,app[:,None],auto[:,None]],axis=1)
    titles=[names[j] for j in ids]+['현행 균형형','앱 균등 자동']
    for p,seed in enumerate(seeds):
        s=slice(253*p,253*(p+1))
        for j,method in enumerate(titles):
            g=mixture[s,j];hit=(g>0).any(-1)
            rawout.append([seed,method,len(g),hit.sum(),hit.mean()*100,*num(g).sum(0).tolist(),stages[s,j,4].sum() if j<len(ids) else ''])
    rows(label+'-시드별',[['시드','방식','회차 수','적중 회차','적중률%','5등','4등','3등','2등','1등','후보 1등'],*rawout])
    rows(label+'-단계',[['방식','후보 적중 평균','후보 1장 이상%','같은 원본 균등10장%','같은 후보 균등10장%','압축 적중률%','같은 후보 균등과 차이%p','전체 적중게임 생존율%','후보5','후보4','후보3','후보2','후보1','최종5','최종4','최종3','최종2','최종1'],*out])
def mainstats(tags,name):
    plan=anchor();keys=plan['check']
    z=read_summary(tags)
    g=z['grades'][:,keys]
    sensitivity(name,keys,g,z['app'],z['random'],z['counts'][:,keys],z['win'],z['p'][::253])
    paired(name,keys,g,z['app'],z['random'])
    print(name,'stats complete',now(),flush=True)
def wait_for(path):
    t=time.monotonic()
    while not (HERE/path).exists() or (HERE/path).stat().st_size<100:
        if time.monotonic()-t>1400:raise TimeoutError(path)
        time.sleep(4)
    if path.endswith('.npz'):
        while not zipfile.is_zipfile(HERE/path):
            if time.monotonic()-t>1400:raise TimeoutError(path)
            time.sleep(.5)
    else:time.sleep(.5)
if __name__=='__main__':
    wait_for('main-전체.csv')
    mainstats(PRIMARY,'기본')
    wait_for('second-전체.csv')
    mainstats(EXTRA,'추가')
    wait_for('check-125.npz')
    for p in range(102,126):wait_for(f'check-{p}.npz')
    for t in NEW:wait_for('app-'+t+'.npz')
    keys,g,app,auto=table()
    _,_,stages,raw,_=fresh()
    sensitivity('새시드',keys,g,app,auto,stages,raw,range(102,126))
    paired('새시드',keys,g,app,auto)
    print('new stats complete',now(),flush=True)
