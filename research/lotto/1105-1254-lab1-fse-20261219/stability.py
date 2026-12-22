from performance import *
import copy
def run():
    lock=locked();j=lock['index']+1
    with np.load(out/'고정게임.npz') as f:
        deck=f['deck'];h=f['h'][:71]
    rows=[];proof=[]
    for label,a,t in periods[:3]:
        for width in (5,10):
            stats=[]
            for left in range(a,t-width+1):
                seq=h[:,a:t].copy()
                seq[:,left-a:left-a+width]=0
                good=seq>0
                link=good[:,:-1]&good[:,1:]
                part=np.stack([q.sum((0,1)) for q in [link,seq>=2,link&(seq[:,1:]>seq[:,:-1]),good]],1)
                stats.append(part[3+j]-part[:4])
            z=np.array(stats)
            for i,ref in enumerate(refs):
                v=z[:,i]
                rows.append([label,ref,width,len(v),(v[:,:2]>0).all(1).sum(),*v.min(0),*(1105+a+v.argmin(0))])
    b=panel(0,True)
    for target in [1105,1186,1205,1219,1242,1254]:
        c=copy.copy(b)
        c.win=b.win.copy()
        t=target-1105
        # Alter the current draw and all subsequent results while holding upstream cards fixed.
        c.win[t:]=np.roll(b.win,31,axis=0)[t:]
        assert np.all(c.win[t:,0]!=b.win[t:,0])
        c.cards=b.cards.copy()
        c.cards[:,:,-2:]=withF(c.cards[:,:,:18],c.win)
        c.ref=b.ref.copy()
        c.ref[:,:,1]=c.cards[:,:,-1]
        c.h=rank(c.cards,c.win).max(-1)
        c.r=rank(c.ref,c.win).max(-1)
        c.anchorwin=(np.bitwise_count(c.fixed&c.win[None,:,0,None])>=3).any(2)
        assert np.array_equal(b.cards[:,:t+1],c.cards[:,:t+1])
        for stage in range(1,5):
            g,_=repeat(stage,c)
            original=deck[:,:,3+stage]
            assert np.array_equal(g[:,:t+1],original[:,:t+1]),(target,stage)
            changed=int((g[:,t+1:]!=original[:,t+1:]).any(2).sum())
            proof.append([target,lock['labels'][stage-1],len(g),0,changed])
    write(out/'연속기간제외.csv',['기간','기준','제외길이','경우의수','두지표우세',*['최저'+m for m in metric],*['제외시작'+m for m in metric]],rows)
    write(out/'전환시점검산.csv','교체시작 후보 시드 교체시작까지변경 이후변경',proof)
    save(out/'기간검산.json',dict(when=time.time(),source=sha('stability.py'),rows=rows,checks=proof))
    print('checked',len(proof),len(rows),stamp())
if __name__=='__main__':run()
