from grid import *
def times(i):return ["","추가"][i]
engine=root.parent/'1105-1254-lab1-l7273-20261218/differences'
def diff(p,i):
    waitall(i)
    g=p['goals']
    keys=baseline+list(dict.fromkeys(g[a] for a in ['main','trend','safest','both'] if a in g))
    while len(keys)<6:keys.append(next(k for k in p['keys'] if k not in keys))
    s,x=games(i,keys)
    n=len(s);a=np.empty((n,150),np.dtype([('a','u8',20),('b',typ,len(keys))]))
    a['a']=s['anchor'];a['b']=x
    results=[]
    pairs=list(dict.fromkeys([g['main'],g['trend']]))
    for k in pairs:
        idx=keys.index(k);perm=[idx]+[j for j in range(len(keys)) if j!=idx]
        scores=[]
        for pos in range(n):
            tmp=a[pos].copy()
            tmp['b']=tmp['b'][:,perm]
            inp=np.int32(len(keys)).tobytes()+tmp.tobytes()
            buf=np.frombuffer(subprocess.check_output([str(engine)],input=inp),'i4').reshape(150,len(keys),4)
            assert np.array_equal(buf[:,:,::2]-buf[:,:,1::2],tmp['b']['v']-tmp['b']['v'][:,:1])
            scores.append(buf)
            if pos%20==0:print(i,k,pos,int(time.time()),flush=True)
        z=np.stack(scores)
        for j in range(1,len(perm)):
            name=keys[perm[j]]
            for span in (50,100,150):
                for h,title in [(0,'자체'),(2,'합산')]:
                    # First hand is the candidate, so the two component counts are loss and gain.
                    gain=z[:,-span:,j,h+1]/N;loss=z[:,-span:,j,h]/N
                    endp=np.ones((n,1))
                    for m in range(span):
                        tab=np.zeros((n,endp.shape[1]+2));u=gain[:,m,None];v=loss[:,m,None]
                        tab[:,2:]+=u*endp;tab[:,:-2]+=v*endp;tab[:,1:-1]+=(1-u-v)*endp;endp=tab
                    s0=endp.mean(0)
                    net=s0@np.arange(-span,span+1)
                    assert abs(net-(gain.mean()-loss.mean())*span)<1e-8 and abs(s0.sum()-1)<1e-9
                    results.append([name,k,title,span,gain.mean()*100,loss.mean()*100,(gain.mean()-loss.mean())*100,net,s0[span+1:].sum()*100,s0[span]*100,s0[:span].sum()*100])
    table(times(i)+'교체효과',['기준 후보 구분 회차수 새당첨% 사라지는당첨% 순증%p 기대회차차이 가상우위% 가상동률% 가상열위%'.split()]+results)
    save(out/(times(i)+'교체검증.json'),dict(source=sha(str(engine)+'.cpp'),engine=sha(engine),time=time.time(),keys=keys,count=len(results),table=sha(out/(times(i)+'교체효과.csv'))))
if __name__=='__main__':
    p=freezeplan()
    for i in [0,1]:diff(p,i)
