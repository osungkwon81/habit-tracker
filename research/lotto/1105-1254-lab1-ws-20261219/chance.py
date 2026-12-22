from finalscore import *
from types import SimpleNamespace
def run():
    lock=decision();names=keys[:3]+lock['labels']
    with np.load(out/'최종선택.npz') as fp:g=fp['card'][:71,100:,1:9]
    s,t,u,m,x=originals()
    b=SimpleNamespace(regime='later',fixed=s['fixed'][:71,100:],anchor=s['anchor'][:71,100:])
    v=exact(b,g,5)
    assert np.array_equal(v[:,:,:2],u['v'][:71,100:,1:3])
    rows=[];score=[]
    for j,name in enumerate(names):
        if j<3:
            late=u['v'][:71,100:,j].mean((0,1))*100/N
            train=u['v'][:71,:100,j].mean((0,1))*100/N
        else:
            info=read(path(j-2)/'기본검산.json')
            train=np.array(info['mean'][0])
            late=v[:,:,j-1].mean((0,1))*100/N
        mean=(train*2+late)/3
        score.append([name,*train,*late,*mean])
    write(out/'계산확률.csv','후보 앞100자체 앞100합산 뒤50자체 뒤50합산 전체자체 전체합산',score)
    save(out/'계산확률.json',dict(when=time.time(),raw=score,verification=fingerprint(v),draws=50,sets=int(np.prod(v.shape[:3]))))
    print('confirmed',len(score),stamp(),flush=True)
if __name__=='__main__':run()
