from extra_pick import *
# Diagnostic upper bounds on fixed shortlists, with no historical winners.
def bounds(plan,i):
    route=plan['goals']['main']
    s,x=getnew(finalists(plan),i)
    score=x['v'][:,:,finalists(plan).index(route)].astype('i8')
    floor=x['v'][:,:,models.index('X-SN01')].astype('i8')
    v=load('T',i)['options']['v'].astype('i8')
    valid=(v>=floor[:,:,None,:]).all(-1)
    assert ((v==score[:,:,None,:]).all(-1)&valid).any(-1).all()
    check=read(ext/'전환한계.json')[['main','extra'][i]]['X-SN01']
    rows=[];longAll=[];longT=[]
    for h,k in enumerate(groups[i]):
        # Each end state stores the best possible path to that candidate for each separate criterion.
        c=[np.unique(v[h,t,valid[h,t]],axis=0) for t in range(150)]
        obs=score[h]
        inc=(np.diff(obs,axis=0)>0).all(-1)
        dec=(np.diff(obs,axis=0)<0).all(-1)
        best=np.zeros(len(c[0]),'i4')
        least=best.copy();run=best.copy()
        streak=0;actual=0;maxrun=0;alive=0;possible=0;forced=0
        for t in range(1,150):
            up=(c[t-1][:,None,0]<c[t][None,:,0])&(c[t-1][:,None,1]<c[t][None,:,1])
            loss=(c[t-1][:,None,0]>c[t][None,:,0])&(c[t-1][:,None,1]>c[t][None,:,1])
            possible+=int(up.any());forced+=int(loss.all())
            best=(best[:,None]+up).max(0)
            least=(least[:,None]+loss).min(0)
            run=np.where(up,run[:,None]+1,0).max(0)
            alive=(alive+1) if inc[t-1] else 0
            actual=max(actual,alive);maxrun=max(maxrun,int(run.max()))
            if run.max()>=1:streak+=1
        assert inc.sum()<=best.max()<=possible and forced<=least.min()<=dec.sum() and actual<=maxrun
        assert possible==streak
        rows.append([k,int(inc.sum()),int(best.max()),int(dec.sum()),int(least.min()),actual,maxrun,possible,forced])
        longAll.append(maxrun);longT.append(actual)
    m=np.asarray(rows).sum(0)
    assert m[7]<=check['maxIncrease'] and m[8]>=check['mustDrop']
    extended(('추가' if i else '')+'연쇄한계',['시드 실제동반상승 최대동반상승 실제동반하락 최소동반하락 실제최장연속상승 최장연속상승 전후선택지간상승가능 전후선택지간하락강제'.split()]+rows)
    return dict(n=len(rows)*149,observed=int(m[1]),maxRise=int(m[2]),observedDrop=int(m[3]),minFall=int(m[4]),longestActual=max(longT),longest=max(longAll),medianLongest=float(np.median(longAll)),adjacentUp=int(m[7]),forced=int(m[8]))
if __name__=='__main__':
    p=waitExt();d={label:bounds(p,i) for i,label in enumerate(('main','extra'))}
    print(d,flush=True)
    save(ext/'연쇄한계.json',dict(**d,created=time.time(),source=sha('path_bounds.py'),plan=sha(ext/'후보확정.json')))
