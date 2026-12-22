from decision import *
def one(tag,part):
    with open(files(tag,part)+'.grid','rb') as f:
        n,k=np.fromfile(f,'i4',2)
        a=np.fromfile(f,'i4').reshape(n,-1)[:,:150*k*5].reshape(n,150,k,5)
    ref=a[:,:,4,:2];q=a[:,:,:,:2]
    low=ref.reshape(n,3,50,2).mean((0,2))*100/N
    rises=(np.diff(ref,axis=1)>0).all(-1)
    data=[];detail=[]
    for count in [9,8,7,5]:
        mask=(a[:,:,:,2]>=count)&(q>=ref[:,:,None]).all(-1)
        assert mask[:,:,4].all()
        upper=np.where(mask[:,:,:,None],q,0).max(2)
        highs=upper.reshape(n,3,50,2).mean((0,2))*100/N
        both=(mask&(q>ref[:,:,None]).all(-1)).any(-1)
        min02=np.maximum(ref,a[:,:,3,:2])
        pass02=(mask&(q>=min02[:,:,None]).all(-1)).any(-1)
        higher=(mask[:,1:]&(q[:,1:]>ref[:,:-1,None]).all(-1)).any(-1)
        if count in (7,5):
            # Only forward table values for feasibility. The optimal sequence is not exported.
            best=[]
            width=mask.sum(-1).max()
            for i in range(n):
                prev=None
                for t in range(150):
                    y=q[i,t,mask[i,t]]
                    if prev is None:score=np.zeros(len(y),int)
                    else:
                        base=score.max()
                        frontier=prev[score==base]
                        # At most one extra rise at a step. A prior best−1 cannot beat base.
                        improves=((y[:,None,0]>frontier[None,:,0])&(y[:,None,1]>frontier[None,:,1])).any(1)
                        score=base+improves.astype(int)
                    prev=y
                best.append(score.max())
                detail.append([tag,count,groups[int(part=='extra')][i],rises[i].sum(),higher[i].sum(),best[-1]])
            assert (np.array(best)>=rises.sum(1)).all() and (np.array(best)<=higher.sum(1)).all()
        data.append([tag,count,both.sum(),pass02.sum(),higher.sum(),(sum(best) if count in (7,5) else ''),*list(low[:,0]),*list(highs[:,0]),*list(low[:,1]),*list(highs[:,1]),highs[2,1]-low[1,1]])
    return data,detail
if __name__=='__main__':
    for part,prefix in [('main',''),('extra','추가')]:
        rows=[];detail=[]
        for t in stages:
            while not Path(files(t,part)+'.checked.json').exists():
                if time.time()>1797593180:raise TimeoutError()
                time.sleep(4)
            a,b=one(t,part)
            rows.extend(a);detail.extend(b)
            print(t,part,a[2],a[3][-1],time.time(),flush=True)
        write(prefix+'상한',[['후보군','E21최소보존','E21양쪽초과가능','E02와E21동시충족','직전E21대비동시상승가능','사후최대동시상승',
              '전기자체기준','중기자체기준','최근자체기준','전기자체상한','중기자체상한','최근자체상한','전기합산기준','중기합산기준','최근합산기준','전기합산상한','중기합산상한','최근합산상한','최근합산상한과중기기준차%p']]+rows)
        write(prefix+'시드별상한',[['후보군','최소보존장수','시드','E21동시상승','직전E21대비상승가능','사후최대동시상승']]+detail)
