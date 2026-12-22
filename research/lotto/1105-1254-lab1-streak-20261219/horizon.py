from observed import *
def tiers(g,top,own):
    # A six-number ticket wins 2nd or better exactly when it is in the seven drawn numbers.
    shape=g.shape[:-1]
    count=np.full(shape,390.)
    collisions=np.zeros(shape,bool)
    for i in range(1,10):
        collisions|=(np.bitwise_count(g[...,i,None]&g[...,:i])>=5).any(-1)
    for p in zip(*np.where(collisions)):
        count[p]=len({int(t)|1<<j for t in g[p] for j in range(45) if not int(t)&(1<<j)})
    cum=np.empty(shape+(7,))
    cum[...,0]=1.;cum[...,1]=own/N
    cum[...,2:4]=top/N
    cum[...,4]=count/math.comb(45,7)
    cum[...,5]=10/N
    cum[...,6]=0
    mass=-np.diff(cum,axis=-1)
    assert mass.min()>=0 and np.max(abs(mass.sum(-1)-1))<1e-13
    return mass
def horizon(p,offset):
    n=len(p);p0=np.zeros((n,6));p0[:,0]=1
    for j in range(offset):
        p0=p0[:,0,None]*p[:,j,0]+(1-p0[:,0,None])*p[:,j,1]
    init=p0[:,0,None]*p[:,offset,0]+(1-p0[:,0,None])*p[:,offset,1]
    val=init.copy()
    free=init.copy()
    chain=np.zeros((n,7));chain[:,0]=init[:,0];chain[:,1]=1-init[:,0]
    upper=np.stack([val[:,:th].sum(1) for th in (2,3,4,5)],axis=1)
    pairs=np.zeros(n);up=np.zeros(n);high=val[:,2:].sum(1)
    for j in range(offset+1,150):
        a,b=p[:,j,0],p[:,j,1]
        pairs+=(1-val[:,0])*(1-b[:,0])
        up+=(val[:,1:5]*(1-np.cumsum(b,axis=1)[:,1:5])).sum(1)
        val=val[:,0,None]*a+(1-val[:,0,None])*b
        high+=val[:,2:].sum(1)
        # Keep paths with no adjacent grade increase, even when a streak has ended.
        free=free[:,0,None]*a+np.cumsum(np.column_stack((free[:,1:],np.zeros(n)))[:,::-1],axis=1)[:,::-1][:,[0,0,1,2,3,4]]*b
        nxt=np.zeros_like(chain)
        nxt[:,0]=chain[:,0]*a[:,0]+chain[:,1:].sum(1)*b[:,0]
        nxt[:,1]=chain[:,0]*(1-a[:,0])
        nxt[:,2:]=chain[:,1:6]*(1-b[:,0,None])
        chain=nxt
    # Static/protected schedules have the same 4th+ odds across both states.
    assert np.allclose(p[:,offset:,0,2:],p[:,offset:,1,2:],atol=1e-14,rtol=0)
    high1=np.column_stack([1-np.prod(1-p[:,offset:,0,th:].sum(2),axis=1) for th in (2,3,4,5)])
    result=[pairs,up,high]
    for cap in (2,3,4,5,7):
        q=np.zeros((n,cap));q[:,0]=init[:,0];q[:,1]=1-init[:,0]
        for j in range(offset+1,150):
            a,b=p[:,j,0,0],p[:,j,1,0]
            nq=np.empty_like(q)
            nq[:,0]=q[:,0]*a+q[:,1:].sum(1)*b;nq[:,1]=q[:,0]*(1-a)
            nq[:,2:]=q[:,1:-1]*(1-b[:,None]);q=nq
        if cap==7:assert np.allclose(q,chain)
        result.append(100*(1-q.sum(1)))
    return np.column_stack([*result,100*(1-free.sum(1)),100*high1])
def main():
    meta,m,_=loadmenu()
    keep=[j for j,g in enumerate(meta['gates']) if g<2]
    keys=[meta['keys'][j] for j in keep]
    save('기간확률계획.json',dict(when=time.time(),keys=keys,plan=sha('horizon.py'),data=sha('고정메뉴.json'),scope='메뉴가 고정되고 전환 기준이 없거나 직전 적중인 설정의 연속 및 상위 등수 발생 분포를 계산한다. 이 결과로 다시 선발하지 않는다.'))
    wait(out/'검산.json',-180)
    top=np.load('rounds/upper.npy')
    proof=read(out/'검산.json')
    assert sha('rounds/upper.npy')==proof['upper']
    check=read(out/'비교.json')['data']
    rows=[]
    for j,k in zip(keep,keys):
        data=m[:71,:,j]
        prob=tiers(data['g'],top[:71,:,j,None,:],data['v'][...,0])
        for offset in (0,50,100):
            res=horizon(prob,offset).mean(0)
            if offset==0:assert abs(res[0]-check[k]['model'][2])<1e-9
            assert abs(res[-1]-100*(1-(1-10/N)**(150-offset)))<1e-10
            rows.append([k,150-offset,*res])
    table('기간확률','방식 기간 기대연속쌍 기대등수상승 기대4등이상 2연속확률 3연속확률 4연속확률 5연속확률 7연속확률 연속상승확률 4등이상확률 3등이상확률 2등이상확률 1등확률',rows)
    save(out/'기간확률.json',dict(time=time.time(),sha=sha(out/'기간확률.csv'),data=rows))
    print(len(rows),int(time.time()))
if __name__=='__main__':main()
