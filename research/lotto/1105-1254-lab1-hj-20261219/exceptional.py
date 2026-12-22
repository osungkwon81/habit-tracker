from scoring import *
import copy
def examine():
    lock=locked();top=lock['winner'];idx=lock['index']+3
    rare=[r for r in read(out/'추가점검.json')['high'] if r[3]<=2]
    skip=sorted(set(r[2] for r in rare))
    draws=np.loadtxt(o.cov/'draws.tsv',dtype='i4')
    audit=[];rows=[];gaps=[]
    for k,seed,rnd,prize,new,miss in rare:
        i=seed-2101;t=rnd-1105
        b=panel(k,True)
        g,h=replay(lock['index']+1,b)
        assert detail(b,g)[i,t].any()
        with np.load(f'cache/out{k}.npz') as z:assert np.array_equal(h,z['h'][:,:,idx])
        src0=recover(k,seed)[t]
        row=draws[rnd-1];assert row[0]==rnd
        nums=set(row[1:7].tolist());bonus=int(row[7])
        def actual(x):
            val={pos+1 for pos in range(45) if int(x)&(1<<pos)}
            assert len(val)==6
            count=len(val&nums)
            return (1 if count==6 else 2 if count==5 and bonus in val else 3 if count==5 else 4 if count==4 else 5 if count==3 else 0),count,int(bonus in val)
        y=[x for x in g[i,t] if actual(x)[0]==prize]
        assert len(y)==1
        x=y[0];a,c,bon=actual(x)
        assert x in src0 and x in b.menu[i,t] and new and miss
        assert all(actual(z)[0]==0 for z in b.base[i,t,1:3].ravel())
        # Replace all labels from this draw onward with other outcomes, leaving the pre-draw choices fixed.
        alt=copy.copy(b);alt.win=b.win.copy();alt.win[t:]=b.win[t-1]
        alt.ref=rank(alt.base,alt.win).max(-1)
        alt.anchorwin=(np.bitwise_count(alt.fixed&alt.win[None,:,0,None])>=3).any(2)
        again,_=replay(lock['index']+1,alt)
        assert np.array_equal(g[:,:t+1],again[:,:t+1])
        audit.append([k,seed,rnd,a,c,bon,int(np.flatnonzero(src0==x)[0])+1,True,True])
    for k in trials+reserved:
        with np.load(f'cache/out{k}.npz') as z:h=z['h'][:71]
        for p,a,t in periods[:3]:
            x=h[:,a:t,[0,1,2,idx]].copy()
            bad=[r-1105-a for r in skip if a<=r-1105<t]
            x[:,bad]=0
            score=eng.cells(x).sum((0,1),dtype='i4')
            for q,name in enumerate(controls+[top]):
                rows.append([k,p,name,len(bad),*score[q],100*score[q,3]/(71*(t-a-len(bad)))])
            for j,name in enumerate(controls):gaps.append([k,p,name,*(score[3]-score[j])])
    write(out/'상위재확인.csv','원본 시드 회차 등수 본번호일치 보너스일치 원본위치 HJ모두실패 결과치환동일',audit)
    write(out/'상위동시제외.csv',['원본','기간','방식','제외수',*metric,'당첨률'],rows)
    save(out/'상위점검.json',dict(when=time.time(),script=sha('exceptional.py'),skip=skip,audit=audit,rows=rows,diff=gaps))
    print(audit,stamp(),flush=True)
if __name__=='__main__':examine()
