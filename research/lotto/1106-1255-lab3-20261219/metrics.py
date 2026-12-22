from grade import *
plan=read('comparison-plan.json')
names={int(k):v for k,v in plan['names'].items()}
primary=plan['final']
keys=primary+plan['other']
assert len(set(keys))==len(keys)==728
def classes(c):
    return '비교 기준' if c in (0,1) else '사전 선정' if c in primary else '참고용'
def pair(first,second,idx):
    assert getcodes(first)+getcodes(second)==primary
    return np.concatenate([load_scores(tag,idx) for tag in [first,second]],axis=2)
def totals():
    a=pair('main','prediction',test)
    b=load_scores('secondary',test)
    c=np.stack([np.fromfile(out/'remaining'/f'{p}.counts','u1').reshape(150,len(getcodes('remaining')),5) for p in test])
    assert keys==getcodes('main')+getcodes('prediction')+getcodes('secondary')+getcodes('remaining')
    raw=np.concatenate([a[:,:,:,:5],b[:,:,:,:5],c],2)
    assert (raw.sum(3)<=10).all()
    return a,raw
def exacts(tags,seeds):
    data=[]
    for tag in tags:
        ids=getcodes(tag)
        m=np.stack([np.fromfile(out/tag/f'{p}.exact','<i4').reshape(150,len(ids)) for p in seeds])
        assert (m>=194130).all() and (m<=1941300).all()
        data.append(m)
    return np.concatenate(data,axis=2)
def scores(counts):
    return counts.sum(3)>0
def winsrow(c,end=1255):
    assert c.ndim==4 and c.shape[2]==len(keys)
    rows=[];lookup={};hits=scores(c)
    for width in [50,100,150]:
        k=c[:,-width:].astype('i4')
        counts=k.sum((0,1))
        h=hits[:,-width:]
        w=h.sum((0,1))
        up=(k[:,:,:,1:].sum(3)>0).sum((0,1))
        streak=(h[:,1:]&h[:,:-1]).sum((0,1))
        diff=w[:,None]-w[None,:2]
        for j,id in enumerate(keys):
            n=len(h)*width
            row=[id,classes(id),names[id],width,end-width+1,end,n,int(w[j]),float(w[j]/n),*map(int,counts[j]),int(counts[j].sum()),float(counts[j].sum()/n/10),int(up[j]),int(streak[j]),*map(float,diff[j]*100/n)]
            assert n>=w[j] and counts[j].sum()>=w[j] and up[j]<=w[j]
            rows.append(row)
            lookup[id,width]=row
    return rows,lookup
title=['번호','구분','방식','기간','시작','마지막','10게임 묶음','당첨 묶음','당첨 회차 비율','5등','4등','3등','2등','1등','당첨 게임','게임당 당첨 비율','4등 이상 묶음','직전과 연속 당첨','균형형 대비 %p','무작위 대비 %p']
def ci(a):
    hit=(a[:,:,:,9]>=3).mean(0)
    point=NormalDist().inv_cdf(0.975)
    adj=NormalDist().inv_cdf(1-0.025/plan['family_size'])
    rng=np.random.default_rng(202612192301)
    rows=[]
    for width in [50,100,150]:
        windows=rng.integers(0,width,size=(10000,width//5,1))
        blocks=((windows+np.arange(5))%width).reshape(10000,width)
        for ref in (0,1):
            d=(hit[-width:,2:]-hit[-width:,[ref]])*100
            mu=d.mean(0);se=d.std(0,ddof=1)/np.sqrt(width)
            wts=np.zeros((len(blocks),width),'i4')
            np.add.at(wts,(np.arange(len(blocks))[:,None],blocks),1)
            boot=(wts.astype(float)@d)/width
            lower,upper=np.quantile(boot,[0.025,0.975],axis=0)
            for j,no in enumerate(primary[2:]):
                rows.append([no,names[no],width,names[ref],mu[j],mu[j]-point*se[j],mu[j]+point*se[j],mu[j]-adj*se[j],mu[j]+adj*se[j],lower[j],upper[j],np.sum(d[:,j]>0),np.sum(d[:,j]==0),np.sum(d[:,j]<0)])
    assert len(rows)==216
    return rows
cititle=['번호','방식','기간','비교 기준','차이 %p','95% 하한','95% 상한','216회 보정 하한','216회 보정 상한','5회 블록 하한','5회 블록 상한','우세 회차','동률 회차','열세 회차']
def export():
    assert Path('deck.done').is_file() and Path('secondary.done').is_file()
    a,c=totals(); rows,lookup=winsrow(c)
    table(out/'전체비교.csv',title,rows)
    table(out/'대표비교.csv',title,[q for q in rows if q[0] in primary])
    pairs=ci(a)
    table(out/'회차차이.csv',cititle,pairs)
    count=scores(c).sum(0)
    grades=c.sum(0)
    table(out/'대표회차별.csv',['회차','번호','방식','시드 수','당첨 묶음','당첨 비율','5등','4등','3등','2등','1등'],[[i+1106,key,names[key],100,count[i,j],count[i,j]/100,*grades[i,j]] for i in range(150) for j,key in enumerate(primary)])
    for n in (50,100,150):
        print('window',n)
        for group in [primary[:2],primary[2:],plan['other']]:
            for i in sorted(group,key=lambda x:-lookup[x,n][7])[:3]:
                q=lookup[i,n]
                print(i,names[i],q[7],q[6],q[9:14])
    print('adjusted positive',sum(r[7]>0 for r in pairs),'negative',sum(r[8]<0 for r in pairs))
    print('first prizes',[(j,lookup[j,150][13]) for j in keys if lookup[j,150][13]])
    save(out/'comparison.json',dict(timestamp=now(),basis=digest('comparison-plan.json'),tables={str(f):digest(f) for f in [out/'전체비교.csv',out/'대표비교.csv',out/'회차차이.csv',out/'대표회차별.csv']}))
if __name__=='__main__':export()
