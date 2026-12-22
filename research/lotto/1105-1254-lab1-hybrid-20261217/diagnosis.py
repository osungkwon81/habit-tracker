from statistics_report import *
def detail(seq,tag):
    grades,z,f,raw,*_=readall(seq)
    diff=np.diff(z,axis=1);fd=np.diff(f,axis=1)
    upper=z[:,1:,:,1].max(-1)
    out=[['방식','기간','전환수','자체 상승','자체 하락','합산 상승','합산 하락','고정20장 하락','합산과 20장 동시하락','자체 상승과 합산 하락','현재54개 합산최대도 직전 합산보다 낮음','20장과 합산의 증감 상관','합산 추가기여 평균%p','직전 대비 자체 변화%p','상승 시 자체 평균 변화%p']]
    for name,i,j in [('전체',0,149),('초기',0,49),('중간',49,99),('최근',99,149)]:
        m=fd[:,i:j]
        for h,k in enumerate(allnames):
            a=diff[:,i:j,h,0];b=diff[:,i:j,h,1]
            out.append([k,name,m.size,(a>0).sum(),(a<0).sum(),(b>0).sum(),(b<0).sum(),(m<0).sum(),((m<0)&(b<0)).sum(),((a>0)&(b<0)).sum(),(upper[:,i:j]<z[:,i:j,h,1]).sum(),round(np.corrcoef(m.ravel(),b.ravel())[0,1],7),round((z[:,0 if i==0 else i+1:j+1,h,1]-f[:,0 if i==0 else i+1:j+1]).mean()*factor,7),round(a.mean()*factor,8),round(a[a>0].mean()*factor,8) if (a>0).any() else ''])
    writer(tag+'합산하락분석',out)
    # Estimate the spread over seeds inside each draw before comparing strategies.
    rows=[['방식','회차','시드 수','그 회차 고정20장 실패 횟수','단독 적중 수','기존 대신 단독 획득','기존에서 단독 상실','D-V 대신 단독 획득','D-V에서 단독 상실','실제 자체 확률%','실제 합산 확률%','20장 확률%']]
    hit=grades.sum(-1)>0;miss=~hit[:,:,:2].any(2);solo=hit[:,:,2:]&miss[:,:,None]
    for h in [0,1,2,allnames.index('R32'),allnames.index('R15'),allnames.index('MS')]:
        for i in range(150):
            cur=solo[:,i,h]
            row=[allnames[h],i+1105,len(seq),miss[:,i].sum(),cur.sum()]
            for ref in [0,2]:
                b=solo[:,i,ref];row.extend([(cur&~b).sum(),(~cur&b).sum()])
            rows.append(row+[*np.round(z[:,i,h,:].mean(0)*factor,8),round(f[:,i].mean()*factor,8)])
    writer(tag+'단독변화내역',rows)
    ranks=[['방식','단위','최근50회','최근100회','최근150회','첫50회','중간50회','맨끝50회']]
    for mode,method in [('자체',hit[:,:,2:]),('합산',hit[:,:,2:]|~miss[:,:,None])]:
        for h,name in enumerate(allnames):
            row=[name,mode]
            for i,j in [(100,150),(50,150),(0,150),(0,50),(50,100),(100,150)]:
                v=method[:,i:j].mean((0,1));row.append(1+(v>v[h]).sum())
            ranks.append(row)
    writer(tag+'적중순위',ranks)
if __name__=='__main__':
    for q,tag in [(mainpanels,''),(morepanels,'추가')]:detail(q,tag)
