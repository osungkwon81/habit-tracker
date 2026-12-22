from score import *
from preserve_run import more
from io import StringIO
pnames=['P32','P31']
def fetch_table(file):
    with (out/(file+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.reader(f))
def evaluate(tag,seq,prefix):
    rows=fetch_table(prefix+'전체비교')
    trs=fetch_table(prefix+'확률전환')
    dates=fetch_table(prefix+'단독당첨회차')
    main=read(out/(prefix+'요약.json'))
    x,z0,g,pick=fetch(tag)
    morep=[more(p) for p in seq];v=np.stack([a['wins'] for a in morep]);t=np.stack([a['games'] for a in morep])
    assert (v[:,:,0,0]==z0[:,:,2,0]).all() and (v[:,:,0,1]>=z0[:,:,2,1]).all()
    for p in [seq[0],seq[-1]]:
        i=seq.index(p)
        with np.load(prev/f'runs/{p}.npz') as ref:f=ref['anchor']
        s=StringIO()
        for r in [0,49,50,99,100,149]:
            print(p,r+1105,f[r],2,*x[i,r],file=s)
            for j in range(2):print(*v[i,r,j],*t[i,r,j],file=s)
        lines=subprocess.check_output([str(prev/'audit')],input=s.getvalue(),text=True).splitlines()
        assert len(lines)==12
    gr=grades(x,t);hit=gr.sum(-1)>0
    h=hit[:,:,2:];miss=~hit[:,:,:2].any(-1);joint=h|~miss[:,:,None];solo=h&miss[:,:,None]
    d=np.diff(v,axis=1)
    for i,k in enumerate(pnames):
        u={};a=d[:,:,i];rise=(a>0).all(2);neg=(a<0).all(2)
        runs=np.zeros(len(seq),int);maxs=runs.copy()
        for q in range(149):runs=(runs+1)*rise[:,q];maxs=np.maximum(maxs,runs)
        n=len(seq)
        u.update(count=rise.sum(),down=neg.sum(),best=maxs.max(),per=rise.sum()/n,reduce=(a<0).sum((0,1)),mean=v[:,:,i].mean((0,1))*factor,segments=v[:,:,i].reshape(n,3,50,2).mean((0,2))*factor,rise01=(a>=815).all(-1).sum(),safe=(v[:,:,i]>=z0[:,:,2]).all(-1).sum(),gain=(v[:,:,i]>z0[:,:,2]).all(-1).sum(),bins={})
        u['delta']=u['mean']-z0[:,:,2].mean((0,1))*factor
        u['first']=v[:,0,i].mean(0)*factor;u['last']=v[:,-1,i].mean(0)*factor
        u['ci']={}
        for j,rk in enumerate(BASE):
            for w,by in [('자체',h),('합산',joint)]:
                base=grades(x,g[:,:,:3]).sum(-1)>0
                ref=base[:,:,2+j] if w=='자체' else (base[:,:,2+j]|~miss)
                u['ci'][rk+w]=conf((by[:,:,i].mean(0)-ref.mean(0))*100)
        trs.append([k,n*149,rise.sum(),rise.mean()*100,rise.sum()/n,u['rise01'],(a>=2444).all(-1).sum(),(a>=4073).all(-1).sum(),neg.sum(),(a>=0).all(-1).sum(),(a==0).all(-1).sum(),maxs.max(),maxs.mean(),*[z for j in range(2) for z in [(a[:,:,j]>0).sum(),(a[:,:,j]==0).sum(),(a[:,:,j]<0).sum()]],*(a[rise].mean(0)*factor),*(a[neg].mean(0)*factor if neg.any() else ['','']),u['safe'],u['gain'],rise[:,:49].sum(),rise[:,49:99].sum(),rise[:,99:].sum(),rise.all(1).sum(),(a>=0).all((1,2)).sum()])
        for label,l,r in [('최근50',100,150),('최근100',50,150),('최근150',0,150),('초기50',0,50),('중간50',50,100)]:
            n0=n*(r-l);b=solo[:,l:r,i].sum();m=miss[:,l:r].sum()
            v0=h[:,l:r,i].sum();j=joint[:,l:r,i].sum();area=v[:,l:r,i].mean((0,1))*factor
            grade=gr[:,l:r,i+2].sum((0,1))
            u['bins'][label]=dict(h=v0,p=100*v0/n0,solo=b/n,b=b,m=m,j=j,jp=100*j/n0,grade=grade,prob=area)
            rows.append([k,label,n,n0,v0,100*v0/n0,m,b,b/n,100*b/m,j,100*j/n0,*area,*grade])
        for j,p in enumerate(seq):
            mask=solo[j,:,i]
            dates.append([p,k,mask[100:].sum(),mask[50:].sum(),mask.sum(),miss[j].sum(),joint[j,:,i].sum(),' '.join(map(str,np.flatnonzero(mask)+1105)),rise[j].sum(),maxs[j]])
        main['data'][k]=u
    for label,table in [('통합비교',rows),('통합전환',trs),('통합단독회차',dates)]:
        assert len({len(r) for r in table})==1
        write(prefix+label,table)
    save(out/(prefix+'통합.json'),main)
    print(tag,main['data']['P32']['count'],main['data']['P32']['mean'],main['data']['P32']['bins']['최근150']['jp'],flush=True)
if __name__=='__main__':
    for tag,seq,prefix in [('main',group1,''),('extra',group2,'추가')]:
        while (not Path(f'runs/p{seq[-1]}.dat').exists() or Path(f'runs/p{seq[-1]}.dat').stat().st_size<150*176) and time.time()<1797514560:time.sleep(1)
        evaluate(tag,seq,prefix)
