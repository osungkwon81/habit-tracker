from extra_score import *
def experiment(p,i):
    s,_=source(i);ref=initial(i)
    n=len(s);coordinates=np.arange(n)[:,None],np.arange(150)[None,:]
    tr=old.truth();fixed=(np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3)
    candidates={k:ref[:,:,j] for j,k in enumerate(models)}
    for t in 'YCNOPQRST':
        z=load(t,i)['options']
        # All candidate sets retained by generators are sorted by own and then combined coverage, with W as floor.
        assert np.all(z['v'][:,:,0,0]==z['v'][:,:,:,0].max(2))
        assert np.all(z['v'][:,:,0]>=ref[:,:,1]['v'])
        if t in 'YCN':
            h,q=grids(t,i)
            a=z[(*coordinates,h[:,:,list(q['rows']).index(t+'-S001')])]
            assert np.array_equal(z[:,:,0]['v'],a['v'])
        candidates[t+'-자체우선']=z[:,:,0]
        if t not in menu:continue
        h,q=readset(t,i)
        for u in ['P00-60-0','P01-60-6','D06-60-6']:
            label=t+'-'+u
            v=z[(*coordinates,h[:,:,list(q['rows']).index(label)])]
            candidates[label]=v
    rows=[];acts=[];segs=[];freq=[]
    for k,v in candidates.items():
        x=v['v'].astype('i8')*100/N
        y=(np.bitwise_count(v['g']&tr[None,:,0,None]).max(-1)>=3)
        one=y&~fixed;two=y|fixed
        d=np.diff(x,axis=1)
        change=(d>0).all(-1).mean(),(d<0).all(-1).mean()
        a=x.reshape(n,3,50,2).mean((0,2))
        b=x.mean((0,1))
        rows.append([k,*b,*[100*h for h in change],*a.T.ravel(),*[u for span in [50,100,150] for u in [y[:,-span:].mean()*100,one[:,-span:].sum()/n,two[:,-span:].mean()*100]]])
        for title,mask in [('동반상승',(d>0).all(-1)),('동반하락',(d<0).all(-1)),('나머지',(d.max(-1)>=0)&(d.min(-1)<=0))]:
            acts.append([k,title,mask.sum(),mask.mean()*100,*d[mask].mean(0),*d[mask].sum(0)/n])
        for w in [1,10,16,26,50]:
            avg=x.mean(0)
            val=np.diff(np.vstack([avg[t:t+w].mean(0) for t in range(151-w)]),axis=0)
            freq.append([k,w,len(val),(val>0).all(-1).sum(),(val<0).all(-1).sum(),*val.sum(0)])
        for h,(l,r) in enumerate([(0,50),(50,100),(100,150)]):
            c=x[:,l:r].mean((0,1));base0=s['fixed'][:,l:r].mean()*100/N
            segs.append([k,1105+l,1104+r,*c,base0,c[1]-base0])
    pre=['','추가'][i]
    extended(pre+'원본선발분리',['방식 자체% 합산% 직전동반상승% 직전동반하락% 초기자체% 중기자체% 최근자체% 초기합산% 중기합산% 최근합산% 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산%'.split()]+rows)
    extended(pre+'전환별기여',['방식 구분 전환수 비율 평균자체변화%p 평균합산변화%p 시드평균자체기여%p 시드평균합산기여%p'.split()]+acts)
    extended(pre+'이동평균',['방식 평균기간 전환수 상승 하락 처음대비끝자체%p 처음대비끝합산%p'.split()]+freq)
    extended(pre+'구간별기여',['방식 시작 종료 자체% 합산% 고정20% 단독확률%'.split()]+segs)
    print(i,len(rows),time.time(),flush=True)
if __name__=='__main__':
    p=waitExt()
    for i in range(2):experiment(p,i)
