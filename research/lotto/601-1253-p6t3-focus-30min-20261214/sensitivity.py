from deliver import *
def analysis():
    tables=[['조건','설정','성공묶음','총묶음','적중률%','5등','4등','3등','2등','1등','균형형보다 높았던 시드','같은 시드','낮았던 시드','시드별 적중률 최솟값%','중앙값%','최댓값%','공정 추첨 적중범위%']]
    details=[['시드','설정','총 회차','적중 회차','적중률%','5등','4등','3등','2등','1등']]
    comparisons=[['구간','방식','대조','평균 차이%p','95하한','95상한','보정하한','보정상한','방식만 성공','대조만 성공']]
    cols=[5,11,14,15,25,6]
    titles=records+['G3 + '+labels[j] for j in cols]
    vv=load_group([*PRIMARY,*EXTRA],True,cols)
    g=np.concatenate((vv['refgrades'],vv['grades']),axis=1)
    h=(g>0).any(-1)
    f=np.concatenate((vv['reffair'],vv['fair']),axis=1)
    assert np.array_equal(vv['refrounds'],np.tile(np.arange(1001,1254),32))
    seeds=[pp for t in [*PRIMARY,*EXTRA] for pp in range(EXT[t][0],EXT[t][0]+4)]
    for si,pp in enumerate(seeds):
        sl=slice(si*253,si*253+253)
        for j,name in enumerate(titles):
            details.append([pp,name,253,int(h[sl,j].sum()),h[sl,j].mean()*100,*[int((g[sl,j]==k).sum()) for k in (5,4,3,2,1)]])
    for a,b,title in [(0,24,'기본'),(24,32,'추가'),(0,32,'합산 참고')]:
        cut=slice(a*253,b*253)
        mat=h[cut].reshape(b-a,253,len(titles))
        means=mat.mean(1)*100
        for j,name in enumerate(titles):
            u=means[:,j]
            delta=u-means[:,0]
            tables.append([title,name,int(h[cut,j].sum()),len(h[cut]),h[cut,j].mean()*100,*[int((g[cut,j]==k).sum()) for k in (5,4,3,2,1)],int((delta>0).sum()),int((delta==0).sum()),int((delta<0).sum()),u.min(),np.median(u),u.max(),f[cut,j].mean()*100/D])
        if a>0:continue
        obs=mat.mean(0)*100
        rng=np.random.default_rng(980018)
        boot=np.empty((500000,len(titles)),'f4')
        for v in range(0,len(boot),1000):
            ii=rng.integers(0,253,(1000,253))+np.arange(1000)[:,None]*253
            w=np.bincount(ii.ravel(),minlength=253000).reshape(1000,253)
            boot[v:v+1000]=w@obs/253
        factor=1000
        for j in [1,2,4,5,6,7,8,9]:
            for k in sorted(set([0,3,4,5])-{j}):
                left=h[cut,j];right=h[cut,k]
                ci=np.quantile(boot[:,j]-boot[:,k],[.025,.975,.025/factor,1-.025/factor])
                comparisons.append([title,titles[j],titles[k],(obs[:,j]-obs[:,k]).mean(),*ci,int((left&~right).sum()),int((right&~left).sum())])
    rows_csv('시드민감도',tables);rows_csv('시드별당첨',details);rows_csv('참고구간',comparisons)
    total={}
    for stem in ['기본','보존','교체']:
        for name,val in json.loads((HERE/(stem+'-distinct.json')).read_text()).items():total.setdefault(val,[]).append(name)
    print('different final lists',len(total),'same',list(v for v in total.values() if len(v)>1))
    assert len(total)==299 and sum(map(len,total.values()))==304
    for row in tables:
        if row[0]=='합산 참고' and row[1] in (titles[0],titles[4],titles[5],titles[7]):print(row)
if __name__=='__main__':analysis()
