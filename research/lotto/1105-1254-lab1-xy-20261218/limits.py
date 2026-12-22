from results import *
def envelope(v,avg):
    a=v.reshape(-1,v.shape[2],2)
    lo=0;hi=1<<22
    best=1e9
    for ix in range(24):
        h=(lo+hi)//2;w=h/(1<<22)
        matrix=w*a[:,:,0]+(1.-w)*a[:,:,1]
        k=matrix.argmax(-1)
        d=a[np.arange(len(a)),k].mean(0)-avg
        e=(w*d[0]+(1-w)*d[1])*100/N
        if e<best:best=e;result=[e,w,*list(d*100/N)]
        if d[0]>d[1]:hi=h
        else:lo=h
    return result
def bound(tags,i):
    s,r=source(i);ref=r['v'][:,:,3];other=r['v'][:,:,2];w=r['v'][:,:,1]
    v=load('N',i)['options']['v'].copy()
    label=['기본','추가'][i];answer={}
    masks=[('W',w),('X10',other),('X01',ref)]
    for m,floor in masks:
        live=np.where((v>=floor[:,:,None]).all(-1)[...,None],v,0)
        limit=live.max(2)
        assert (limit>0).all()
        can=(live[:,1:]>floor[:,:-1,None]).all(-1).any(2)
        high=limit.reshape(len(s),3,50,2).mean((0,2))*100/N
        avg=ref.mean((0,1))
        normal=envelope(live,avg);rising=envelope(live[:,100:],avg)
        answer[m]=dict(combined=normal,monotone=rising,byBlock=high,allow=can.sum(),deny=(~can).sum(),total=can.size,maxima=limit.mean((0,1))*100/N)
        print(label,m,round(normal[0],6),round(rising[0],6),(~can).sum(),can.size,time.time(),flush=True)
    return answer
if __name__=='__main__':
    plan=wait_chosen();ans=[]
    for i in [0,1]:
        a=bound(plan['tags'],i);ans.append(a)
        tag=plan['chosen']['main']
        score=grids(tag[0],i)[1]['rows'][tag]
        assert min(score['delta'])<=a['W']['combined'][0]+1e-9
    save(out/'상승제약.json',dict(main=ans[0],extra=ans[1]))
