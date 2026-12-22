from test import *
import math
D=math.comb(45,6)
gradeOrder=[5,4,3,2,1]
def saveCsv(stem,rows):
    with (HERE/(stem+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows(rows)
def combine(panels):
    ds={}
    for p in panels:
        tag=f'panel{p}'
        with np.load(HERE/f'ref{p}.npz') as base,np.load(HERE/f'{tag}.npz') as study,np.load(HERE/f'{tag}-deep.npz') as z:
            assert study['cases'].tolist()==ALL and z['cases'].tolist()==freeze()
            rows=study['rounds']
            assert np.array_equal(rows,base['rounds']) and np.array_equal(z['rounds'],rows)
            with np.load(HERE/f'control{p}.npz') as b,np.load(HERE/f'panel{p}-fair.npz') as s:
                assert np.array_equal(b['rounds'],rows)
                for k in ['games','fair','grades']:ds.setdefault('bridge'+k,[]).append(b[k])
                for k in ['area','fair']:ds.setdefault('extra'+k,[]).append(s[k])
            for category,obj in [('app',base),('new',study),('deep',z)]:
                for k in ('raw','stage','grades','fair','rounds','seed','cases','games'):
                    if k in obj.files and (k!='games' or category!='new'):
                        ds.setdefault(category+k,[]).append(obj[k])
            assert np.array_equal(study['raw'][:,0].sum(-1),base['raw'])
            for j,c in enumerate(z['cases']):
                assert np.array_equal(z['grades'][:,j,0],study['grades'][:,ALL.index(c),1])
    return {k:np.concatenate(v) for k,v in ds.items()}
def summary(data):
    rr=data['approunds'];targets=freeze()
    n=len(rr)
    rows=[]
    def add(title,raw,stage,games,fair,g):
        assert np.array_equal(results(games,rr),g)
        diff=np.diff(np.sort(games,axis=-1))
        assert np.all(diff>0) and (np.bitwise_count(games)==6).all()
        row=dict(title=title,raw=raw,stage=stage,fair=fair*100./D,
            area=np.bitwise_count(np.bitwise_or.reduce(games,axis=1)),
            hit=(g>0).any(axis=1),grades=g,matches=np.bitwise_count(games&WIN[rr-1,None]).mean(1))
        rows.append(row)
    for j,title in enumerate(['현행 균형형','기존 B032 + M021','기존 B032 + Z1','앱 균등 자동']):
        add(title,data['appraw'] if j<3 else None,data['appstage'][:,int(j>0)] if j<3 else None,
            data['appgames'][:,j],data['appfair'][:,j],data['appgrades'][:,j])
    for j,c in enumerate(targets):
        for k,x in enumerate(['M021','Z1']):
            add(name(c)+' + '+x,data['newraw'][:,c//10].sum(-1),data['newstage'][:,ALL.index(c)].sum(-1),
                data['deepgames'][:,j,k],data['deepfair'][:,j,k],data['deepgrades'][:,j,k])
    for j,method in enumerate(['M021','Z1']):
        add('R00S5 + '+method,data['appraw'],data['newstage'][:,ALL.index(5)].sum(-1),
            data['bridgegames'][:,j],data['bridgefair'][:,j],data['bridgegrades'][:,j])
    return rows
def metrics(row,ix):
    def avg(k):return round(float(row[k][ix].mean()),6) if row[k] is not None else ''
    g=row['grades'][ix]
    return [row['title'],len(g),avg('raw'),avg('stage'),int(row['hit'][ix].sum()),round(100*row['hit'][ix].mean(),6),
            *[(g==i).sum().item() for i in gradeOrder],round((g>0).mean()*100,6),avg('fair'),avg('area'),avg('matches')]
def interval(rows):
    rng=np.random.default_rng(20261214)
    comps=[]
    for i in range(4,len(rows)-2):
        if i%2==0:comps.append((i,0,'raw'))
        comps.extend([(i,0,'hit'),(i,1+i%2,'hit')])
    assert len(comps)<=15
    a=np.stack([(rows[i][k].astype(float)-rows[j][k]).reshape(-1,253).mean(0)*(100 if k=='hit' else 1) for i,j,k in comps],1)
    def boot(block):
        result=[]
        for _ in range(50):
            idx=rng.integers(0,253,size=(1000,math.ceil(253/block)))
            if block>1:idx=((idx[:,:,None]+np.arange(block))%253).reshape(1000,-1)[:,:253]
            result.append(a[idx].mean(1))
        return np.concatenate(result)
    pct=np.quantile(boot(1),[.025,.975,.025/15,1-.025/15],axis=0).T
    sensitivity=np.quantile(boot(8),[.025,.975],axis=0).T
    ret=[['후보','비교','지표','차이','하한95','상한95','보정하한','보정상한','8회블록하한','8회블록상한']]
    for ix,(i,j,k) in enumerate(comps):
        ret.append([rows[i]['title'],rows[j]['title'],'원본 개수' if k=='raw' else '최종 %p',
                    *np.round([a[:,ix].mean(),*pct[ix],*sensitivity[ix]],6)])
    return ret
def write_families(ds,panels):
    r=ds['newraw'];st=ds['newstage'];g=ds['newgrades']
    risk=np.load(HERE/'공정추첨_원본편차.npz')
    vol=np.sqrt(risk['var'].mean(0))
    refs=ds['appraw']
    rawtable=[['원본','평균','평균차','회차별시드평균의 표준편차','하위10%','중앙값','상위10%','400개이상 비율%','공정추첨 표준편차','5등평균','4등평균','3등평균','2등평균','1등평균']]
    for k in range(16):
        x=r[:,k].sum(-1)
        v=x.reshape(-1,253).mean(0)
        rawtable.append([f'R{k:02d}',*np.round([x.mean(),x.mean()-refs.mean(),v.std(ddof=1),
            *np.quantile(v,[.1,.5,.9]),100*(x>=400).mean(),vol[k],*r[:,k].mean(0)],6)])
    saveCsv('원본16종',rawtable)
    targets=freeze()
    agg=[['조합','원본 평균','260개 평균','단순선발 적중률%','M021 적중수','M021 적중률%','5등','4등','3등','2등','1등','M021 게임당 적중률%','M021 새시드 적중률%','사전선정','공정추첨 M021 적중범위%','공정추첨 단순선발 적중범위%','M021 사용 번호 수']]
    for j,c in enumerate(ALL):
        x=g[:,j,1]
        win=(x>0).any(-1)
        agg.append([name(c),r[:,c//10].sum(-1).mean(),st[:,j].sum(-1).mean(),
                    (g[:,j,0]>0).any(-1).mean()*100,win.sum(),win.mean()*100,
                    *[(x==rank).sum() for rank in gradeOrder],(x>0).mean()*100,win[1012:].mean()*100,int(c in targets),ds["extrafair"][:,j,1].mean()*100/D,ds["extrafair"][:,j,0].mean()*100/D,ds["extraarea"][:,j,1].mean()])
    saveCsv('조합128개',agg)
    return rawtable,agg
def tables(panels):
    ds=combine(panels)
    rows=summary(ds)
    num=len(rows[0]['hit'])
    salts=[i for p in panels for i in range(p,p+4)]
    assert num==253*len(salts)
    sections=[('전체',slice(None)),('기존시드',slice(0,1012)),('추가시드',slice(1012,None)),('1001~1126',ds['approunds']<=1126),('1127~1253',ds['approunds']>1126)]
    sections+=[('p'+str(p),slice(j*253,(j+1)*253)) for j,p in enumerate(salts)]
    comp=[['범위','방법','10게임 묶음 수','원본 평균','260개 평균','당첨 묶음 수','당첨률%','5등','4등','3등','2등','1등','게임당 적중률%','공정추첨 적중 범위%','사용 번호 수','게임당 일치 수']]
    for label,ix in sections:
        for row in rows:comp.append([label,*metrics(row,ix)])
    saveCsv('구간별비교',comp)
    ci=interval(rows)
    saveCsv('짝지은차이',ci)
    raw,agg=write_families(ds,panels)
    pairs=[['방법','현행과 동시 적중','해당 방법만 적중','현행만 적중','둘 다 미적중','시드별 우세','시드별 동률','시드별 열세']]
    for row in rows[1:]:
        a,b=rows[0]['hit'],row['hit']
        d=b.reshape(-1,253).sum(1).astype(int)-a.reshape(-1,253).sum(1).astype(int)
        pairs.append([row['title'],(a&b).sum(),(~a&b).sum(),(a&~b).sum(),(~a&~b).sum(),
                      (d>0).sum(),(d==0).sum(),(d<0).sum()])
    saveCsv('같은회차대조',pairs)
    byround=[['회차','방법','시드수','원본평균','후보평균','당첨묶음수','당첨률%','5등','4등','3등','2등','1등','공정추첨 적중범위%']]
    for r in range(1001,1254):
        for row in rows:
            v=metrics(row,ds['approunds']==r)
            byround.append([r,*v[:11],v[12]])
    saveCsv('회차별비교',byround)
    print('GROUPS',num,flush=True)
    for v in comp[1:len(rows)+1]:print(v[1],*v[3:14])
    print('intervals',[(v[0],v[2],*np.round(v[3:6],3).tolist()) for v in ci[1:] if v[1]=='현행 균형형'])
    print('extras',raw[1][1:9],max(agg[1:],key=lambda r:r[5])[:11])
if __name__=='__main__':
    tables(P)
