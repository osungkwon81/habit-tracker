from extra_score import *
from gain_loss import diff
def pair(plan,i):
    g=plan['goals']
    keys=finalists(plan);source0,hands=getnew(keys,i)
    compare=list(dict.fromkeys([models[4],models[3],models[5],g['main'],g['highest'],g['protected'],g['relaxed'],g['sameRule'],g['fall']]))
    if len(compare)<6:compare+=models[:3]
    data=np.empty((len(hands),150),np.dtype([('a','u8',20),('games',typ,len(compare))]))
    data['a']=source0['anchor']
    data['games']=hands[:,:,[keys.index(k) for k in compare]]
    def task(itr):
        j,ref=itr;buf=data[j].copy()
        order=list(range(len(compare)));order[0],order[ref]=order[ref],order[0]
        buf['games']=buf['games'][:,order]
        inp=np.int32(len(compare)).tobytes()+buf.tobytes()
        t0=time.time()
        x=np.frombuffer(subprocess.check_output([str(diff)],input=inp),'i4').reshape(150,len(compare),4)
        assert np.array_equal(x[:,:,::2]-x[:,:,1::2],buf['games']['v']-buf['games']['v'][:,:1])
        if j%15==0:print(i,j,ref,round(time.time()-t0,1),time.time(),flush=True)
        return x[:,order]
    pre=['','추가'][i]
    with ThreadPoolExecutor(max_workers=2) as w:a=np.stack(list(w.map(task,itertools.product(range(len(data)),[0,1])))).reshape(len(data),2,150,len(compare),4)
    path=ext/(pre+'확률교체.bin')
    with path.open('xb') as f:a.tofile(f)
    rows=[]
    for j in range(2):
        for k,tag in enumerate(compare):
            for span in (50,100,150):
                y=a[:,j,-span:,k]
                for ix,label in [(0,'자체'),(2,'합산')]:
                    x=y[:,:,ix:ix+2].mean((0,1))*100/N
                    distribution=np.ones((len(data),1))
                    for t in range(span):
                        w1=y[:,t,ix:ix+1]/N;l1=y[:,t,ix+1:ix+2]/N
                        q=np.zeros((len(data),distribution.shape[1]+2))
                        q[:,2:]+=w1*distribution;q[:,:-2]+=l1*distribution;q[:,1:-1]+=(1-w1-l1)*distribution
                        distribution=q
                    d=distribution.mean(0)
                    delta=d@np.arange(-span,span+1)
                    assert abs(d.sum()-1)<1e-9 and abs(delta-(x[0]-x[1])*span/100)<1e-8
                    rows.append([compare[j],tag,label,span,*x,x[0]-x[1],delta,100*d[span+1:].sum(),100*d[span],100*d[:span].sum()])
    extended(pre+'교체효과',['비교기준 후보 구분 구간 새적중% 소실% 순증%p 기대당첨회차차이 고정묶음승% 고정묶음동률% 고정묶음패%'.split()]+rows)
    save(ext/(pre+'교체기록.json'),dict(keys=compare,sha=sha(path),diff=sha(diff),source=sha(str(diff)+'.cpp'),time=time.time()))
if __name__=='__main__':
    p=waitExt()
    for i in [0,1]:pair(p,i)
