from screen import HERE, WORK, WIN, BONUS, POOL, DRAWS, write_json
from compare import SLICES
import numpy as np
import sys, gzip, hashlib

def shortlist(order,seed):
    # Draw the same 60+40 offsets without accessing the outcome.
    u64=(1<<64)-1
    state=seed^0x525342414E44
    def below(size):
        nonlocal state
        while True:
            state=(state+0x9e3779b97f4a7c15)&u64
            x=state
            x=((x^(x>>30))*0xbf58476d1ce4e5b9)&u64
            x=((x^(x>>27))*0x94d049bb133111eb)&u64
            x^=x>>31
            if x>=((1<<64)%size):
                return x%size
    offsets=list(range(160))
    for first,width,quota in [(160,1040,60),(1200,10800,40)]:
        for i in range(quota):
            lo=i*width//quota
            offsets.append(first+lo+below((i+1)*width//quota-lo))
    return order[offsets]

def trace(tag):
    panels,start,end=SLICES[tag]
    model_ids=[0,32,96,128]
    summary=np.load(HERE/f'{tag}.npz')
    idx=[summary['methods'].tolist().index(i) for i in model_ids]
    total=np.zeros((len(panels),end-start+1,len(idx),5),dtype='u2')
    rankstats=np.zeros((len(panels),end-start+1,len(idx),10),dtype='u2')
    for ip,panel in enumerate(panels):
        for i,r in enumerate(range(start,end+1)):
            record=np.fromfile(WORK/f'{panel}-{r}.bin',POOL,count=1)[0]
            m=record['features']['mask'].astype('u8')
            sc=record['features']['scores'].astype('f8')
            order=np.argsort(-(sc[:,0]+(-.20*sc[:,1]+.20*sc[:,2])),kind='stable')
            mixed=shortlist(np.arange(12000),int(record['seed']))
            for j,positions in enumerate([np.arange(260),mixed,order[:260],order[mixed]]):
                picked=summary['games'][ip,i,idx[j]]
                masks=m[positions]
                match=masks[:,None]==picked[None,:]
                if not np.all(match.sum(axis=0)==1):
                    raise ValueError((tag,panel,r,model_ids[j],'selection outside shortlist'))
                ranks=np.argmax(match,axis=0)
                rankstats[ip,i,j]=ranks+1
                h=np.bitwise_count(masks&WIN[r-1])
                bonus=(masks&BONUS[r-1])!=0
                total[ip,i,j]=[(h==6).sum(),((h==5)&bonus).sum(),((h==5)&~bonus).sum(),(h==4).sum(),(h==3).sum()]
    assert np.array_equal(summary['stages'][:,:,1],total[:,:,0])
    np.savez_compressed(HERE/f'{tag}-stages.npz',methods=model_ids,shortGrades=total,chosenRanks=rankstats)
    print(tag,'candidate sets verified:',len(panels)*(end-start+1)*len(idx),flush=True)

if __name__=='__main__':
    for task in sys.argv[2:]:trace(task)
