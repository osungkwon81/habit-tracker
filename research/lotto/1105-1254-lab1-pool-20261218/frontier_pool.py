from rank_pool import *
def bound(d):
    x=d[:,:,0].copy();y=d[:,:,1].copy()
    bad=(x<0)|(y<0)
    x[bad]=-1;y[bad]=-1
    assert (x.max(1)>=0).all() and (y.max(1)>=0).all()
    low=0;high=1<<26
    res=1000000.0;shares=None
    for i in range(27):
        w=(low+high)//2
        k=(w*x.astype('i8')+((1<<26)-w)*y.astype('i8')).argmax(1)
        a=x[np.arange(len(k)),k].mean()
        b=y[np.arange(len(k)),k].mean()
        z=(w*a+((1<<26)-w)*b)/(1<<26)
        if z<res:res=z;shares=(w/(1<<26),a,b)
        if a>b:high=w
        else:low=w
    return res*100/N,shares
def run(part):
    src,items,lut,ix=combined(part)
    val=items['v'].copy()
    del items
    label='기본' if part=='main' else '추가'
    n=len(val);ref0=val[:,:,3];r0=ref0.mean((0,1))*100/N
    delta=(val-ref0[:,:,None])
    rows=[];temporal=[];records={}
    selection=frozen()
    picks=selection['selected']
    keys=list(dict.fromkeys(ref+list(picks.values())))
    sels=selected_h(part,lut,keys)
    for t in order:
        a=val[:,:,4:] if t=='X' else val[:,:,ix==t]
        cap=a[:,:,:,0].max(2);highest=(cap==1875065)
        full=np.where(a[:,:,:,0]==cap[:,:,None],a[:,:,:,1],-1).max(-1)
        b=a-ref0[:,:,None]
        improved=(b>0).all(-1).any(2)
        g=np.where((b>=0).all(-1)[...,None],b,0)
        z=g.max(2);avg=z.mean((0,1))*100/N
        recent=z.reshape(n,3,50,2).mean((0,2))*100/N
        rows.append([label,t,cap.mean()*100/N,highest.sum(),full.mean()*100/N,improved.sum(),*((avg+r0) if t!='U' else ['','']),*avg,*(recent[-1])])
    d=delta[:,:,1:];m=d.reshape(-1,d.shape[2],2)
    f,p=bound(m)
    byperiod=ref0.reshape(n,3,50,2).mean((0,2))*100/N
    maxima=np.where((d>=0).all(-1)[...,None],d,0).max(2)
    high=byperiod+maxima.reshape(n,3,50,2).mean((0,2))*100/N
    a=val[np.arange(n)[:,None,None],np.arange(150)[None,:,None],sels]
    for i,k in enumerate(keys):
        v=a[:,:,i]
        own=v.mean((0,1))*100/N
        fwd=np.diff(v,axis=1)
        d1=v-ref0
        increase=(fwd>0).all(-1)
        mean=d1.mean((0,1))*100/N
        if k==picks['main']:assert min(mean)<=f+1e-11 and d1.min()>=0
        bands0=v.reshape(n,3,50,2).mean((0,2))*100/N
        cum=np.cumsum(v,axis=1)
        cumup=(cum[:,1:]*(np.arange(1,150)[None,:,None])>cum[:,:-1]*np.arange(2,151)[None,:,None]).all(-1)
        temporal.append([label,k,*own,*mean,min(mean),increase.sum(),cumup.sum(),(d1>0).all(-1).sum(),((d1==0).all(-1)).sum(),(d1>=0).all(-1).sum(),(d1.mean(1)>0).all(-1).sum(),(np.diff(bands0,axis=0)>0).all(),*bands0.T.ravel()])
        mask=(v[:,:,0]==1875065)
        records[k]=dict(mean=own,delta=mean,up=increase.sum(),cumup=cumup.sum(),perfect=mask.sum(),bands=bands0,upSeed=((d1.mean(1)>0).all(-1)).sum(),freq=(((fwd>0).all(-1)).sum(1)>((np.diff(ref0,axis=1)>0).all(-1)).sum(1)).sum())
    out=dict(cap=f,shares=p,baseline=byperiod,limit=high,gap=high[2]-byperiod[1],details=records,when=time.time())
    print(part,'upper',f,'limit',out['gap'],'chosen',records[picks['main']]['delta'],time.time(),flush=True)
    return out,rows,temporal
if __name__=='__main__':
    while not (result/'선발확정.json').exists():
        if time.time()>1797596030:raise TimeoutError()
        time.sleep(5)
    r={};cases=[];periods=[]
    for mode in ('main','extra'):
        r[mode],q,w=run(mode)
        cases+=q;periods+=w
    save(result/'도달범위.json',r)
    write('원본별상한',[['구분','원본','각회최고자체평균%','자체이론상한도달수','같은회자체최대시합산%','두확률초과가능건수','S10유지시최고자체평균%','S10유지시최고합산평균%','자체개선한도%p','합산개선한도%p','최근자체개선한도%p','최근합산개선한도%p']]+cases)
    write('확률변화',[['구분','설정','자체%','합산%','자체차%p','합산차%p','더작은개선폭%p','직전동시상승','누적평균동시상승','S10둘다초과','S10둘다동일','S10둘다이상','평균동반개선시드','연속상승','전기자체%','중기자체%','최근자체%','전기합산%','중기합산%','최근합산%']]+periods)
