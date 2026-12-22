from scoring import *
def run():
    lock=locked()
    choice=lock['winner'];idx=lock['index']+3
    summary=read(out/'통합.json')
    blocks=[];group=[];evidence=[];singles=[]
    for k in trials+reserved:
        with np.load(f'cache/out{k}.npz') as f:
            h=f['h'][:71];new=f['new'][:71,:,idx-3];g=f['rank'][:71,:,idx]
        for s,t,j in np.argwhere(g>=3):
            evidence.append([k,2101+s,1105+t,6-g[s,t,j],int(new[s,t,j]),int(h[s,t,1]==0 and h[s,t,2]==0)])
        for title,a,b in periods[:3]:
            part=h[:,a:b]
            obs=eng.cells(part)
            by=obs.sum(1,dtype='i4')
            for i,ref in enumerate(controls):
                delta=obs[:,:,idx].sum(0,dtype='i4')-obs[:,:,i].sum(0,dtype='i4')
                group.append([k,title,ref,delta])
                paired=by[:,idx]-by[:,i]
                singles.append([k,title,ref,*((paired>0).sum(0)),(paired[:,:2]>0).all(1).sum(),*np.median(paired,0)])
                for lim in (1,5,10):
                    values=[]
                    for left in range(b-a-lim+1):
                        d=delta.sum(0)-delta[left:left+lim].sum(0)
                        if left+lim<b-a:d[::2]-=delta[left+lim,::2]
                        values.append(d)
                    z=np.array(values)
                    blocks.append([k,title,ref,lim,len(z),(z[:,:2]>0).all(1).sum(),*z.min(0),*(1105+a+z.argmin(0))])
                    if lim==1:
                        q=next(v for v in summary['diff'] if v[:5]==[k,'기본',title,choice,ref])
                        assert q[9:13]==z.min(0).tolist() and q[21]==blocks[-1][5]
    ci=[]
    for tag,banks in [('기본',[0]),('신규10',trials[1:]),('이전4',reserved)]:
        for title,a,b in periods[:3]:
            for ref in controls:
                p=np.mean([x[3] for x in group if x[0] in banks and x[1:3]==[title,ref]],0)/71
                for i,n in enumerate(metric):
                    v=p[int(i in [0,2]):,i]
                    ci.append([tag,title,ref,n,*interval(v*(100 if i==3 else len(v)),lock['designs']*36)])
    write(out/'대표시드차이.csv',['원본','기간','기준',*['우세'+k for k in metric],'두항목우세',*['중앙차이'+k for k in metric]],singles)
    write(out/'대표구간제외.csv',['원본','기간','기준','길이','경우','두항목우세',*['최저'+k for k in metric],*['제외시작'+k for k in metric]],blocks)
    write(out/'대표상위게임.csv','원본 시드 회차 등수 신규여부 둘다실패',evidence)
    write(out/'대표원본별구간.csv','원본 기간 기준 지표 차이 95하한 95상한 보정하한 보정상한',ci)
    save(out/'추가점검.json',dict(when=time.time(),blocks=blocks,ci=ci,singles=singles,high=evidence,source=sha('effects.py')))
    print('checked',len(blocks),len(evidence),stamp())
if __name__=='__main__':run()
