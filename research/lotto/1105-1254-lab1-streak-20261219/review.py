from observed import *
def check():
    meta,m,ids=loadmenu();s,_=allrefs();truth=rowdata()
    u=dict(actual())
    src=read('선발등록.json')
    a,b,g=np.array([x[1:] for x in src['policies']]).T
    pick=[t[0] for t in src['atoms']]
    y=freeze()
    count=len(a)
    assert y['labels']['main']=='W_FW30_A4800' and len(pick)==146
    ar=np.memmap('rounds/actions',dtype='u1',mode='r',shape=(71,100,count))
    hist=np.memmap('rounds/grades',dtype='u1',mode='r',shape=(71,100,count))
    score=np.memmap('rounds/rates',dtype='i8',mode='r',shape=(71,count,2))
    training=0;total=0;primary=meta['keys'].index('W_FW30_A4800')
    rng=gates(s['seed'])
    for i,key in enumerate(seeds):
        path=folder('united')/f'{key}.bin'
        data=np.fromfile(path,dataTypeFor(244))['options']
        ix=np.fromfile(f'cases/{key}.ix','u1').reshape(150,-1)
        masks=data['g']
        assert (np.bitwise_count(masks)==6).all() and np.max(masks)<1<<45
        for l in range(1,10):
            assert (np.bitwise_count(masks[:,:,l,None]&masks[:,:,:l])<=1).all()
        own,combined=np.moveaxis(data['v'],-1,0)
        z0=4+48*2;x=own[:,z0:z0+48];j=combined[:,z0:z0+48]
        # Vectors are compared lexicographically. Resolve ties in the same registration order.
        best=x+3*j
        first=z0+np.argmax(np.where(best==best.max(1,keepdims=True),j,0),axis=1)
        opt=np.where(combined>=combined[:,0,None]-4800,own,0)
        then=np.argmax(np.where(opt==opt.max(1,keepdims=True),combined,0),axis=1)
        assert np.array_equal(first,ix[:,pick.index('FW30')]) and np.array_equal(then,ix[:,pick.index('A4800')])
        assert np.array_equal(np.stack((first,then),axis=1),ids[i,:,primary])
        total+=len(data)*244
        if i>=71:continue
        old=np.zeros(count,dtype='i4');repeated=np.zeros(count,dtype=bool);dry=np.zeros(count,dtype=bool)
        prior=None;total0=np.zeros((count,2),dtype='i8')
        matched=np.bitwise_count(masks[:100]&truth[:100,0,None,None])
        bonus=(masks[:100]&truth[:100,1,None,None])!=0
        grades=np.where(matched<3,0,np.where(matched==6,5,np.where(matched==5,3+bonus,matched-2))).max(-1)
        for t in range(100):
            keep=(old>0)
            change=((g==1)&keep)|((g==2)&(old==1))|((g==3)&(old>=2))|((g==4)&repeated)|((g==5)&dry)|((g==8)&rng[i,t])
            if t and not u['f'][i,t-1]:change|=(g==6)|((g==7)&keep)
            action=ix[t,np.where(change,b,a)]
            latest=grades[t,action]
            total0+=data['v'][t,action]
            assert np.array_equal(action,ar[i,t]) and np.array_equal(latest,hist[i,t])
            repeated=keep&(latest>0);dry=(t>0)&~keep&(latest==0)
            old=latest
            training+=count
        assert np.allclose(total0,score[i],rtol=0,atol=0)
        if i%15==0:print(i,training,time.time(),flush=True)
    rows=[]
    for j,key in enumerate(meta['keys']):
        hand=m['g'][:71,:,j][np.arange(71)[:,None],np.arange(150)[None,:],u['action'][:71,:,j]]
        count=np.bitwise_count(hand&truth[None,:,0,None])
        own,joint=np.moveaxis(u['v'][:71,:,j],-1,0)*100/N
        base=s['fixed'][:71]*100/N
        alone=joint-base
        both=own-alone
        pat=0
        for k in range(1,10):
            pat+=np.bitwise_count(hand[:,:,k,None]&hand[:,:,:k]).sum(2)
        countused=np.bitwise_count(np.bitwise_or.reduce(hand,axis=2))
        meet=np.bitwise_count(hand[:,:,:,None]&s['anchor'][:71,:,None,:]).sum((2,3))
        for label,a,b in windows[:3]:
            r=slice(a,b)
            hit=u['h'][:71,r,j]>0;fixed=u['f'][:71,r]
            assert np.array_equal(hit,(count[:,r]>=3).any(2))
            rows.append([key,label,own[:,r].mean(),base[:,r].mean(),both[:,r].mean(),alone[:,r].mean(),joint[:,r].mean(),(hit&fixed).mean()*100,(hit&~fixed).mean()*100,count[:,r].mean(),100*(count[:,r]>=3).mean(),countused[:,r].mean(),60-countused[:,r].mean(),pat[:,r].mean()/45,meet[:,r].mean()/200])
    table('중복분석','방식 기간 자체확률 고정두방식확률 동시당첨확률 단독당첨확률 합산확률 동시당첨률 단독당첨률 게임당일치 게임당당첨률 서로다른번호 번호재사용 내부평균공유 다른방식과평균공유',rows)
    save(out/'선발검산.json',dict(when=time.time(),training=training,menu=total,allFirstAndThen=ns*150*2,rows=len(rows),script=sha('review.py')))
    print(training,total,time.time(),flush=True)
if __name__=='__main__':check()
