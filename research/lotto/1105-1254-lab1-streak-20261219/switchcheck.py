from observed import *
def analyze():
 meta,m,_=loadmenu();truth=rowdata();u=actual();rows=[]
 trials=16384;salt=0x7D932D33AF3CC154
 save('전환대조계획.json',dict(time=time.time(),keys=['main','guard'],salt=str(salt),prob=.225,repeats=trials,frozen=sha(out/'선정확정.json'),scope='후보 고정 뒤에 확인하는 전환 시점 비교. 실제 150회에서 같은 메뉴를 사용하고 전환 시점을 독립 난수로 바꾼다. 당첨과 무관한 22.5% 전환. 우열 또는 채택 기준으로 사용하지 않는다.'))
 store={}
 for label in ['main','guard']:
    name=meta['goals'][label];col=meta['keys'].index(name);assert meta['gates'][col]==1
    g=m['g'][:,:,col]
    mat=np.bitwise_count(g&truth[None,:,0,None,None]);bn=(g&truth[None,:,1,None,None])!=0
    h=np.where(mat==6,5,np.where(mat==5,3+bn,np.maximum(mat.astype('i4')-2,0))).max(-1)
    allgrade=grade(g,truth)
    assert np.array_equal(h,((allgrade>0)*np.arange(1,6)).max(-1))
    active=u['action'][:,:,col];actualh=u['h'][:,:,col]
    assert np.all(active[:,0]==0) and np.array_equal(active[:,1:],actualh[:,:-1]>0)
    assert np.array_equal(actualh,np.take_along_axis(h,active[:,:,None],axis=2)[:,:,0])
    store[name]={}
    for prefix,a,b in [('기본',0,71),('추가',71,81)]:
        k=b-a;alt=h[a:b,:,1];first=h[a:b,:,0];obs=actualh[a:b]
        expected_hit=.775*(first>0)+.225*(alt>0)
        store[name][prefix]={}
        for tag,l in [('최근150',0),('최근50',100)]:
            stride=slice(l,None);n=150-l;true=obs[:,stride]
            focus=obs[:,l:-1]>0;y=first[:,l+1:];q=alt[:,l+1:]
            switched=int(focus.sum())
            gained=int((focus&(q>0)&(y==0)).sum());lost=int((focus&(q==0)&(y>0)).sum())
            def metric(v):
                win=v>0;seq=win[...,1:]&win[...,:-1]
                up=win[...,:-1]&(v[...,1:]>v[...,:-1])
                return np.stack([w.sum((-1,-2))/k for w in (seq,v>=2,up,win)],axis=-1)
            measure=metric(true);normal=metric(first[:,stride]);constant=metric(alt[:,stride])
            chance=expected_hit[:,stride];exact=(chance[:,1:]*chance[:,:-1]).sum()/k
            result= dict(actual=measure,first=normal,then=constant,expected=exact,trigger=switched,gained=gained,lost=lost)
            rng=np.random.default_rng(salt+a+l);sim=[]
            firstx,altx=first[:,stride].astype('u1'),alt[:,stride].astype('u1')
            for _ in range(trials//128):
                gate=rng.integers(0,40,size=(128,k,n),dtype='u1')<9
                sim.append(metric(np.where(gate,altx,firstx)))
            sim=np.concatenate(sim)
            assert abs(sim[:,0].mean()-exact)<.04
            result.update(sim=sim.mean(0),lo=np.quantile(sim,.025,axis=0),hi=np.quantile(sim,.975,axis=0),ge=(sim>=measure).mean(0))
            store[name][prefix][tag]=result
            rows.append([name,prefix,tag,switched,gained,lost,normal[0],constant[0],measure[0],exact,result['lo'][0],result['hi'][0],result['ge'][0]*100])
 table('전환대조','방식 시드 구간 직전당첨수 전환으로얻은쌍 전환으로잃은쌍 평소만 전환후만 실제전환 무관전환기대 무관하한 무관상한 같은값이상비율',rows)
 save(out/'전환대조.json',dict(time=time.time(),data=store))
 print(time.time())
if __name__=='__main__':analyze()
