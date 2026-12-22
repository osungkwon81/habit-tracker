from scoring import *
def conditional(k):
    lock=locked()
    b=panel(k,True)
    ref=lock['index']+3
    if k==0:
        with np.load(out/'기본게임.npz') as f:selected=f['deck'][:71,:,ref]
    else:
        chosen0,_=replay(lock['index']+1,b)
        selected=chosen0[:71]
    with np.load(f'cache/out{k}.npz') as f:
        h=f['h'][:71];ranks=f['rank'][:71];new=f['new'][:71,:,ref-3]
    assert np.array_equal(src.levels(selected,b.win),ranks[:,:,ref])
    def one(i):
        raw=recover(k,seeds[i])
        result=np.empty((150,10),'u8')
        for t in range(150):
            retained=selected[i,t][~new[i,t]].tolist()
            no=set(b.base[i,t,1:3].ravel().tolist())
            assert all(x in no for x in retained)
            rnd=np.random.default_rng(int(b.noise[i,t])^0x1B84D8AAC93F64A5)
            for turn in range(16):
                for x in raw[t,rnd.integers(0,12000,256)].tolist():
                    if x not in no and all((x&y).bit_count()<=1 for y in retained):retained.append(x)
                    if len(retained)==10:break
                if len(retained)==10:break
            assert len(retained)==10,(i,t,k)
            result[t]=retained
        # Diagnostic only. Both sets of picks are already fixed for every draw.
        def grade(g):
            c=np.bitwise_count(g&b.win[:,0,None])
            bonus=(g&b.win[:,1,None])!=0
            return np.where(c<3,0,np.where(c==6,5,np.where(c==5,3+bonus,c-2))).astype('u1')
        raw_best=grade(raw).max(1)
        menu=b.menu[i].reshape(150,-1)
        available=grade(menu)
        before=available.max(1)
        for pos in range(10):
            clash=(~new[i,:,pos,None])&(np.bitwise_count(menu&selected[i,:,pos,None])>1)
            available[clash]=0
        after=available.max(1)
        final=np.where(new[i],ranks[i,:,ref],0).max(1)
        assert (raw_best>=before).all() and (before>=after).all() and (after>=final).all()
        return result,np.column_stack([raw_best,before,after,final])
    with ThreadPoolExecutor(max_workers=4) as workers:
        results=list(workers.map(one,range(71)))
    ctrl=np.stack([v[0] for v in results])
    stages=np.stack([v[1] for v in results])
    confirm(ctrl)
    test=src.levels(ctrl,b.win)
    other=test.max(2)
    lines=[];deltas={};loss=[]
    for p,a,t in periods[:3]:
        baseline=h[:,a:t,ref]
        fail=(h[:,a:t,1:3]==0).all(-1)
        for level in range(1,6):
            for desc,mask in [('모두낙첨',fail),('해당등수미달',(h[:,a:t,1:3]<level).all(-1))]:
                tract=(stages[:,a:t][mask]>=level).sum(0)
                assert tract[-1]==(baseline[mask]>=level).sum()
                loss.append([k,p,desc,6-level,mask.sum(),*tract])
        pair=[]
        for tag,y,g in [('대표',baseline,ranks[:,a:t,ref]),('무작위',other[:,a:t],test[:,a:t])]:
            z=eng.cells(y).sum(0,dtype='i4');pair.append(z)
            lines.append([k,p,tag,100*(y>0).mean(),*z.sum(0),*[(g==m).sum() for m in range(1,6)],(fail&(y>0)).sum(),(fail&(y>=2)).sum()])
        deltas[p]=pair[0]-pair[1]
    save(f'cache/control{k}.json',dict(when=time.time(),name=lock['winner'],plan=sha('대조계획.md'),source=sha('matched.py'),rows=lines,deltas=deltas,digest=eng.fingerprint(ctrl),loss=loss))
    print('matched',k,stamp(),flush=True)
def finish():
    rows=[];blocks=[]
    for k in trials+reserved:
        z=read(f'cache/control{k}.json')
        assert z['plan']==sha('대조계획.md') and z['source']==sha('matched.py')
        rows+=z['rows'];blocks.append(z)
    write(out/'신규대조.csv',['원본','기간','방식','당첨률',*metric,*grades,'단독당첨','단독상위'],rows)
    write(out/'단계별미선택.csv',['원본','기간','조건','해당등수이상','대상','원본12000','32개순위표합집합','보존게임과양립','최종신규'],[s for z in blocks for s in z['loss']])
    lines=[]
    for desc,seq in [('기본',[0]),('신규10',trials[1:]),('이전4',reserved)]:
        for tag,a,t in periods[:3]:
            d=np.mean([np.array(row['deltas'][tag]) for row,k in zip(blocks,trials+reserved) if k in seq],axis=0)/71
            for j,m in enumerate(metric):
                v=d[int(j in (0,2)):,j]
                lines.append([desc,tag,m,*interval(v*(100 if j==3 else len(v)),locked()['designs']*36)])
    write(out/'신규차이.csv','원본 기간 지표 차이 95하한 95상한 보정하한 보정상한',lines)
    save(out/'대조집계.json',dict(when=time.time(),rows=rows,diffs=lines,loss=[s for z in blocks for s in z['loss']]))
if __name__=='__main__':
    for v in sys.argv[1:]:
        if v=='finish':finish()
        else:conditional(int(v))
