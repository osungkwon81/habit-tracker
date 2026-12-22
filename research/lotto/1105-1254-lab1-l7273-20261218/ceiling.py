from rank import *
def calculate(tags,part):
    s,v,g=stages(tags[-1],part)
    u=measures(g);x=s['fixed'];n=len(x)
    series=[];products=[];stat={}
    tag0='' if part=='main' else '추가'
    flags=read(result/'선발확정.json')['chosen']
    names0,path,_,_=compiled(tags,part)
    anchor=np.diff(x,axis=1)
    row,idx=np.arange(n)[:,None],np.arange(150)[None,:]
    for k in list(dict.fromkeys(codes+list(flags.values()))):
        a=v[row,idx,path[:,:,names0.index(k)]]
        gap=a[:,:,1]-x
        d=np.diff(a,axis=1)
        rises=(d>0).all(-1)
        parts=[]
        for t in range(3):
            ss=slice(t*50,t*50+50)
            parts.append([*list(a[:,ss].mean((0,1))*100/N),x[:,ss].mean()*100/N,gap[:,ss].mean()*100/N])
        stat[k]=dict(corr=np.corrcoef(anchor.ravel(),d[:,:,1].ravel())[0,1],anchorDown=(anchor<0).sum(),recovered=((anchor<0)&(d[:,:,1]>0)).sum(),counter=((anchor<0)&rises).sum(),windows=parts)
    for tag in tags:
        stats=np.loadtxt(prefix_for(tag,part).with_suffix('.ceiling'),dtype=int)
        sizes=[29]+[read(work/f'runs/{t}/등록.json')['cols'] for t in order(tag)[1:]]
        size=sum(sizes);recs=np.unique(stats[stats[:,1]==size],axis=0)
        assert recs.shape==(n,7)
        g1=v[:,:,:size];g2=u[:,:,:size,:2]
        floor=(g1>=v[:,:,3:4]).all(-1)
        a=(g1>v[:,:,3:4]).all(-1)
        also=(g1>=v[:,:,3:5].max(2,keepdims=True)).all(-1)
        bonus=(g1>v[:,:,3:5].max(2,keepdims=True)).all(-1)
        for base,min0 in [('L2',7),('L2',8),('L2',9),('L72',7),('L72',8),('L72',9)]:
            eligible=floor&(g2[:,:,:,0]>=7)&(g2[:,:,:,int(base=='L72')]>=min0)
            hi=np.where(eligible[:,:,:,None],g1,v[:,:,3:4]).max(2)*100/N
            ts=[hi[:,t*50:t*50+50].mean((0,1)) for t in range(3)]
            products.append([tag,base,min0,eligible.any(-1).sum(),(a&eligible).any(-1).sum(),(also&eligible).any(-1).sum(),(bonus&eligible).any(-1).sum(),*hi.mean((0,1)),*np.array(ts).reshape(-1)])
            if base=='L2' and min0==7:
                new=(g1[:,1:]>v[:,:-1,3:4]).all(-1)&eligible[:,1:]
                assert np.array_equal(new.any(-1).sum(1),recs[:,2])
                assert np.array_equal((a&eligible).any(-1).sum(1),recs[:,4])
                assert np.array_equal((bonus&eligible).any(-1).sum(1),recs[:,5])
                past=np.diff(v[:,:,3,:],axis=1)
                recover=(new.any(-1)&(past[:,:,1]<=0)).sum()
                limit=recs[:,6]
                series.append([tag,size,n*149,recs[:,2].sum(),recs[:,3].sum(),limit.sum(),limit.max(),recover])
    raw=np.stack([np.loadtxt(str(file('E',p))+'.audit',dtype='i8') for p in s['seq']])
    assert (raw[:,:,3]==raw[:,:,4]+raw[:,:,5]).all()
    assert np.array_equal(raw[0,:,0],np.arange(1105,1255))
    reach=dict(roots=raw[:,:,1].sum(),legal=raw[:,:,2].sum(),valid=raw[:,:,3].sum(),pruned=raw[:,:,4].sum(),tested=raw[:,:,5].sum(),
               count=(raw[:,:,9]>0).sum(),meanMaximum=raw[:,:,10:12].mean((0,1))*100/N)
    save(result/(tag0+'분석.json'),dict(stats=stat,one=reach))
    write(tag0+'상승가능횟수',[['후보군','선발전배치','전환수','직전L72기준상승가능','직전L72양쪽0.01%p가능','사후최대전환합계','시드별최대','L72합산정체하락시상승가능']]+series)
    write(tag0+'보존과확률범위',[['후보군','보존방식','최소보존','가능','양쪽L72초과','양쪽L72L73이상','양쪽L72L73초과','자체상한','합산상한','전기자체상한','전기합산상한','중기자체상한','중기합산상한','최근자체상한','최근합산상한']]+products)
    print(part,'maxima',series[-1],products[-6],reach,flush=True)
if __name__=='__main__':
    for p in ['main','extra']:calculate('OABCDE',p)
