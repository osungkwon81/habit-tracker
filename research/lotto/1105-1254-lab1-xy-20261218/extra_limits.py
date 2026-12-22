from extra_pick import *
from limits import envelope
def analyze(plan,i):
    inputs,refs=source(i);r=initial(i)['v']
    v=load('T',i)['options']['v'];n=len(r)
    # T retains all efficient parent points. Compare the best attainable positive weighted sums.
    for t in menu[:-1]:
        a=load(t,i)['options']['v']
        for d in [0,1,3,9,10000]:
            assert ((v[...,0]+d*v[...,1].astype('i8')).max(2)>=(a[...,0]+d*a[...,1].astype('i8')).max(2)).all()
    answer={}
    for j in (1,3,4,5):
        floor=r[:,:,j]
        live=(v>=floor[:,:,None]).all(-1)
        assert live.any(-1).all()
        cut=np.where(live[...,None],v,0)
        shift=cut[:,1:]-floor[:,:-1,None]
        can=(shift>0).all(-1).any(-1)
        decline=(shift<0).all(-1).all(-1)
        dropout=((shift[...,1]<0).all(-1))
        impossible=~can
        peak=cut.max(2)
        a0=envelope(cut,r[:,:,4].mean((0,1)))
        blocks=peak.reshape(n,3,50,2).mean((0,2))*100/N
        span=can.size
        answer[models[j]]=dict(n=span,maxIncrease=can.sum(),notPossible=impossible.sum(),mustDrop=decline.sum(),mustLoseCombined=dropout.sum(),peak=peak.mean((0,1))*100/N,periods=blocks,limit=a0)
        print(i,models[j],int(impossible.sum()),int(decline.sum()),int(dropout.sum()),np.round(a0[0],6),time.time(),flush=True)
    x=answer[models[3]]
    key=plan['goals']['main']
    a=readset(key[0],i)[1]['rows'][key]
    assert a['up']<=x['maxIncrease'] and a['down']>=x['mustDrop']
    assert min(a['delta'])<=x['limit'][0]+1e-10
    return answer
if __name__=='__main__':
    p=waitExt();save(ext/'전환한계.json',dict(main=analyze(p,0),extra=analyze(p,1)))
