from metrics10 import load_chunk,selections,writej,HERE,WIN,results
import sys,numpy as np
def measure(tag):
    d=load_chunk(tag)
    x=selections(d,[0,121,257,258,259,260])
    exposure=np.bitwise_count(np.bitwise_or.reduce(x,axis=2))
    available=np.bitwise_count(np.bitwise_or.reduce(d['group'],axis=1))
    use=np.zeros(exposure.shape,dtype='u2')
    worst=np.zeros_like(use)
    for j in range(1,10):
        c=np.bitwise_count(x[:,:,j,None]&x[:,:,:j])
        use+=c.sum(axis=-1,dtype='u2')
        worst=np.maximum(worst,c.max(axis=-1))
    lower=60-available[:,None]
    assert np.all(use>=lower)
    filled=(exposure==available[:,None])
    packed=filled&(use==lower)&(worst<=1)
    stats=dict(eligibleNumbers=available.mean(),maximum=available.max().item(),minimum=available.min().item(),structures={})
    for j,k in enumerate([0,121,257,258,259,260]):
        stats['structures'][k]=dict(meanRange=exposure[:,j].mean(),saturates=int(filled[:,j].sum()),
           overlapAtMostOne=int((worst[:,j]<=1).sum()),meanOverlap=use[:,j].mean(),minimumPairCostReached=int(packed[:,j].sum()))
    print(tag,stats['eligibleNumbers'],stats['structures'][260],(d['fair'].mean(axis=0)/81450.6).round(4),flush=True)
    writej(tag+'-layouts.json',stats)
if __name__=='__main__':
    for t in sys.argv[2:]:measure(t)
