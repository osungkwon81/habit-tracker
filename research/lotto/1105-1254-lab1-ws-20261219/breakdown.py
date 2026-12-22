from decide import *
def run(stage):
    p=path(stage);d=read(p/'점검.json')
    conf=read(p/'설정.json')
    rec=[];parts=[];leave=[]
    for z,k in [('기본',0),('재생성',stage)]:
        b=Bank(k)
        card,h=replay(b,getphase(stage),conf,[d['best']])
        h=np.concatenate([b.ref[:,:,:3],h],2)
        labels=keys[:3]+[d['label']]
        alt=np.concatenate([np.stack(b.refcards[:3],axis=2),card],axis=2)
        x=aggregate(h)
        fixed=b.anchorwin.mean(0)
        for j,line in enumerate(labels):
            q=alt[:,:,j]
            overlap=np.bitwise_count(q[:,:,:,None]&b.anchor[:,:,None,:]).sum((2,3))/200
            coverage=np.bitwise_count(np.bitwise_or.reduce(q,2))
            patt=np.zeros(b.shape,dtype='i4')
            for t in range(1,10):patt+=np.bitwise_count(q[:,:,t,None]&q[:,:,:t]).sum(2,dtype='i4')
            win=h[:,:,j]>0
            walk=win.mean(0)
            rec.append([z,line,b.n,overlap.mean(),coverage.mean(),60-coverage.mean(),patt.mean()/45,np.corrcoef(fixed,walk)[0,1],walk.std()*100,walk.mean()*100,(win&~b.anchorwin).mean()*100,(win|b.anchorwin).mean()*100])
            for i in range(0,100,20):
                a=aggregate(h[:,i:i+20,j])
                parts.append([z,line,1105+i,1124+i,*a.sum(0)])
        for r in range(3):
            for start0,t in [(0,100),(0,50),(50,50)]:
                sub=h[:,start0:start0+t]
                assert sub.shape[1]==t
                D=aggregate(sub[:,:,3]).astype('i4')-aggregate(sub[:,:,r])
                for gap in [1,5,10]:
                    gaps=[]
                    for u in range(t-gap+1):
                        q=D.sum(0)-D[u:u+gap].sum(0)
                        if u+gap<t:q[[0,2]]-=D[u+gap,[0,2]]
                        gaps.append(q)
                    v=np.asarray(gaps)
                    if t==100 and gap==1:
                        check=d['first' if k==0 else 'second']['robust'][r]
                        assert np.array_equal(np.minimum(v.min(0),D.sum(0)),check)
                    leave.append([z,keys[r],1105+start0,1104+start0+t,gap,len(gaps),*((v>0).sum(0)),*((v.min(0))),int((v[:,:2]>0).all(1).sum())])
    write(p/'번호공유.csv','원본 후보 시드 다른방식과공유 사용번호 재사용 내부공유 고정방식과상관 회차표준편차 자체적중 단독적중 합산적중',rec)
    write(p/'20회구간.csv',['원본','후보','첫회','끝회',*metric],parts)
    write(p/'제외진단.csv',['원본','기준','첫회','끝회','제외길이','구간수',*['앞섬'+s for s in metric],*['최악'+s for s in metric],'핵심모두앞섬'],leave)
    print(stage,d['label'],[[r[0],r[1],round(r[3],3),round(r[7],3),round(r[9],2)] for r in rec])
if __name__=='__main__':run(int(sys.argv[1]))
