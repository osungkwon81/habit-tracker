from scoring import *
def summarize_gaps():
    lock=locked();i=lock['index']+3
    model=names(lock)
    condition=read(out/'대조집계.json')
    rows=[];pref=[]
    for k in trials+reserved:
        with np.load(f'cache/out{k}.npz') as data:
            h=data['h'][:71];n=data['new'][:71].sum(3)
        for p,a,t in periods[:3]:
            sub=h[:,a:t]
            miss=(sub[:,:,1:3]==0).all(2)
            a0=sub[:,:,0][miss]
            z0=sub[:,:,i][miss]
            same=next(r for r in condition['rows'] if r[:3]==[k,p,'대표'])
            assert [int((z0>0).sum()),int((z0>1).sum())]==same[-2:]
            for ix,name in enumerate(model):
                w=sub[:,:,ix][miss]
                cnt=[int((w>=minrank).sum()) for minrank in range(1,6)]
                if ix in (1,2):assert cnt[0]==0
                fresh=float(n[:,a:t,ix-3][miss].mean()) if 3<=ix<13 else None
                rows.append([k,p,name,int(miss.sum()),*cnt,100*cnt[0]/miss.sum(),fresh,int(((w>0)&(a0==0)).sum()),int(((w==0)&(a0>0)).sum())])
            g=(z0>0).astype('i4')-(a0>0).astype('i4')
            gains,losses=rows[i-len(model)][-2:]
            assert int(g.sum())==gains-losses
            high=(z0>1).astype('i4')-(a0>1).astype('i4')
            index=np.nonzero(miss)[1]
            pref.append((k,p,np.column_stack([np.bincount(index,weights=f,minlength=t-a) for f in (g,high,np.ones(len(g)))])))
    cis=[]
    for label,codes in [('기본',[0]),('신규10',trials[1:]),('이전4',reserved)]:
        for p,a,t in periods[:3]:
            v=np.mean([x[2] for x in pref if x[0] in codes and x[1]==p],axis=0)
            for col,name in enumerate(['5등이상','4등이상']):
                delta=v[:,col].sum()/v[:,2].sum()
                resid=100*(delta+(v[:,col]-delta*v[:,2])/v[:,2].mean())
                cis.append([label,p,name,*interval(resid,lock['designs']*36)])
    write(out/'동시낙첨.csv','원본 기간 방식 동시낙첨 5등이상 4등이상 3등이상 2등이상 1등 회복률 평균신규 기존실패후보성공 기존성공후보실패',rows)
    write(out/'회복률차이.csv','원본 기간 등수 차이 95하한 95상한 보정하한 보정상한',cis)
    save(out/'동시낙첨.json',dict(rows=rows,ci=cis,when=time.time(),source=sha('complement.py')))
if __name__=='__main__':summarize_gaps()
