from adaptive import *
import csv,math
from statistics import NormalDist
import numpy as np
out=Path('results')
idlist=['A','D','E',29,27,273,271,272,24,21,18]
tiers=tiers+[273]
name={'A':'A 기존 3×10','D':'D 6×5 조정','E':'E 30게임 직접 설계',29:'H29 전체 한 게임 교체',27:'H27 유형별 한 게임 교체',271:'H27F 첫 5게임 보호',272:'H27N 한 번호씩 교체',24:'H24 유형별 두 게임 교체',21:'H21 유형별 세 게임 교체',18:'H18 유형별 네 게임 교체'}
name[273]='H27E E 배치 직접 활용'
basefmt=np.dtype([('g','<u8',(30,)),('n','<i4',(3,))])
newfmt=np.dtype([('g','<u8',(30,)),('n','<i4',(3,)),('fallback','<i4')])
rawfmt=np.dtype([('t','<i4'),('p','<i4'),('seed','<u8'),('g','<u8',(30,)),('n','<i4',(3,)),('padding','<i4')])
assert rawfmt.itemsize==272
panels=list(range(2101,2201))+list(range(3001,3011))
families=['균형형','실험실2','실험실1']
grades=['5등','4등','3등','2등','1등']
def output(file,fields,rows):
    if (out/file).exists():
        with (out/file).open(encoding='utf-8-sig') as f:
            got=list(csv.reader(f))
        assert got==[fields]+[list(map(str,line)) for line in rows],file
        return
    with (out/file).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fields)
        for r in rows:
            assert len(r)==len(fields),(file,len(r),len(fields));w.writerow(r)
def origin(panels,first):
    a=np.stack([np.fromfile(f'hands/{p}.origin',rawfmt) for p in panels])
    assert np.all(a['t']==np.arange(first,first+150)) and np.all(a['p']==np.array(panels)[:,None])
    for j,p in enumerate(panels):
        z=np.loadtxt(P/f'input/{p}.tsv',dtype='<u8')
        assert np.array_equal(a[j]['g'],z[:,3:]) and np.array_equal(a[j]['seed'],z[:,2])
    return a
def olddata():
    x=np.stack([np.fromfile(f'base/X{p}.raw',basefmt).reshape(150,7) for p in panels])
    e=np.stack([np.fromfile(f'base/E{p}.raw',basefmt) for p in panels])
    assert np.array_equal(x[:,:,0]['g'],origin(panels,1106)['g'])
    ref={'A':x[:,:,0],'D':x[:,:,3],'E':e}
    assert np.all(e['n'][:,:,0]==4815760)
    return ref
def rank(x,first):
    g=x['g'];u=np.loadtxt('base/draws.tsv',dtype='i4')[first-1:first+149]
    assert np.array_equal(u[:,0],np.arange(first,first+150))
    b=np.uint64(1)<<(u[:,1:].astype(np.uint64)-1)
    win=b[:,:6].sum(1,dtype=np.uint64);bonus=b[:,6]
    matches=np.bitwise_count(g&win[None,:,None])
    result=np.maximum(matches.astype(np.int16)-2,0)
    result+=(matches==6)|((matches==5)&((g&bonus[None,:,None])>0))
    assert ((result>0)==(matches>=3)).all() and result.max()<=5
    return result
def verify_set(g,r):
    u=np.loadtxt('base/draws.tsv',dtype='i4')[1105:]
    verified=0
    for p in range(len(g)):
        for t in range(150):
            if p>0 and t not in [0,49,50,99,100,149] and r[p,t].max()<3:continue
            y=set(map(int,u[t,1:7]))
            for i,val in enumerate(g[p,t]):
                s=int(val);a=set()
                while s:a.add((s&-s).bit_length());s&=s-1
                n=len(a&y)
                k=5 if n==6 else 4 if n==5 and int(u[t,-1]) in a else max(n-2,0)
                assert len(a)==6 and k==r[p,t,i]
                verified+=1
    return verified
def valid(k,x,ref):
    g=x['g'];a=ref['g']
    assert np.all(np.bitwise_count(g)==6) and g.max()<(1<<45) and np.all(np.diff(np.sort(g,axis=2),axis=2)>0)
    if k in tiers:
        assert np.all(x['n']>=ref['n'])
        keep=(g==a).reshape(len(g),150,3,10)
        assert keep.sum(3).min()>= (9 if k>=27 else k//3)
        if k==29:assert keep.sum((2,3)).min()>=29
        if k==272:assert np.bitwise_count(g&a).min()>=5
        if k==271:assert keep[:,:,:,:5].all()
        assert np.all((x['fallback']==0)|np.all(g==a,axis=2))
def prize(r):return np.array([(r==d).sum() for d in range(1,6)])
def retained(a,g):
    return np.stack([(g==a[:,:,j,None]).any(2) for j in range(30)],axis=-1)
def longest(h):
    m=np.zeros(len(h),'i4');cur=m.copy()
    for z in h.T:cur=(cur+1)*z;m=np.maximum(m,cur)
    return np.median(m)
def comparisons(res):
    rows=[];rng=np.random.default_rng(912201239)
    q=NormalDist();pair=[(k,a) for k in tiers for a in ['A','D','E']]
    for w in [50,100,150]:
        start=rng.integers(0,w,(10000,w//5,1))
        idx=((start+np.arange(5))%w).reshape(10000,w)
        for v,desc in [(1,'5등 이상'),(2,'4등 이상')]:
            scores={k:(r[:100,-w:].max(2)>=v).mean(0)*100 for k,r in res.items()}
            for i,j in pair:
                d=scores[i]-scores[j];delta=d.mean();se=d.std(ddof=1)/math.sqrt(w)
                m=q.inv_cdf(.975)*se;adj=q.inv_cdf(1-.025/(len(pair)*6))*se
                lo,hi=np.quantile(d[idx].mean(1),[.025,.975])
                rows.append([w,desc,name[i],name[j],delta,delta-m,delta+m,delta-adj,delta+adj,lo,hi])
    output('회차차이.csv',['기간','기준','신규','대조','차이 %p','95% 하한','95% 상한','144개 비교 하한','144개 비교 상한','5회 구간 재표집 하한','5회 구간 재표집 상한'],rows)
def judge():
    lock=read('runs/locked.json')
    assert lock['program']==digest('runner') and lock['state']==digest(state(6))
    for file,h in read('base/DE.json')['files'].items():assert h==digest(file)
    refs=olddata()
    old1=origin(list(range(3341,3357)),805);old2=origin(list(range(2001,2017)),955)
    early={'A':(old1,old2)}
    for d in lock['files']:
        f=d['file'];k=d['tier']
        assert digest(f)==d['sha'] and d['rule']==read(state(6))['tier'][str(k)]['winner']['spec']
        x=np.fromfile(f,newfmt).reshape(142,150)
        refs[k]=x[32:];early[k]=[x[:16],x[16:32]]
    pin=read('runs/direct-saved.json')
    assert pin['fixed']==digest('runs/direct.json')
    doc=pin['file']
    assert doc['sha']==digest(doc['file']) and doc['rule']==read('runs/direct.json')['winner']['spec']
    direct=np.fromfile(doc['file'],newfmt).reshape(142,150)
    refs[273]=direct[32:];early[273]=[direct[:16],direct[16:32]]
    results={};older=[];details=[];summary=[];surv=[];bytype=[];checks=0;rare=[];chunks=[];comparison={}
    for k,v in early.items():
        for first,x,orig in zip([805,955],v,[old1,old2]):
            valid(k,x,orig)
            y=rank(x,first);keep=(x['g']==orig['g']).sum(-1)
            older.append([name[k],first,first+149,keep.mean(),*list(x['n'].mean((0,1))/N),(y.max(2)>0).mean(),*prize(y)])
    previous=list(csv.reader(open('base/핵심비교.csv',encoding='utf-8-sig')))[1:]
    for k in idlist:
        x=refs[k];a=refs['A'];valid(k,x,a)
        r=rank(x,1106);results[k]=r;checks+=verify_set(x['g'],r)
        keep=retained(a['g'],x['g']);ar=results['A']
        if k in tiers:assert np.array_equal(keep,(x['g']==a['g']))
        changed=(~keep).sum(-1);ret=keep.sum(-1)
        same=np.bitwise_count(x['g']&a['g']).sum(2)/180
        for j in range(3):
            cut=slice(10*j,10*j+10)
            old=ar[:100,:,cut];survive=keep[:100,:,cut]
            bytype.append([name[k],families[j],survive.sum(2).mean(),*prize(old),*prize(old*survive)])
        for seq,(tag,s) in enumerate([('기본 100개',slice(0,100)),('추가 10개',slice(100,110)),('단일 2101',slice(0,1))]):
            for width in [50,100,150]:
                window=(s,slice(-width,None))
                y=r[window];old=ar[window];q=keep[window]
                hit=y.max(2)>0;before=old.max(2)>0
                cover=x['n'][window].mean((0,1))/N;paid=prize(y);won=hit.sum()
                row=[name[k],tag,width,1256-width,1255,hit.size,won,hit.mean(),*paid,int((y.max(2)>=2).sum()),(y.max(2)>=2).mean(),*cover,ret[window].mean(),same[window].mean() if k in tiers+['A'] else '',(hit&~before).sum(),(before&~hit).sum(),(hit[:,1:]&hit[:,:-1]).sum()/len(y),longest(~hit),int(x['fallback'][window].sum()) if k in tiers else 0]
                assert row[6]==before.sum()+row[20]-row[21]
                summary.append(row)
                if seq:continue
                left=prize(old*q);total=prize(old)
                assert np.all(paid>=left)
                surv.append([name[k],width,*total,*left,*(total-left),*(paid-left),left[1:].sum(),total[1:].sum(),left[1:].sum()/total[1:].sum()])
                if k in ['A','D','E']:
                    prior=next(z for z in previous if z[0][0]==k and int(z[2])==width)
                    assert np.array_equal(paid,list(map(int,prior[8:13]))) and int(prior[6])==won
                    assert max(abs(cover-np.array(prior[21:24],dtype=float)))<1e-10
                comparison[k,width]=row
        for j in range(150):
            y=r[:100,j];details.append([name[k],1106+j,(y.max(1)>0).sum(),*prize(y),ret[:100,j].mean(),x['n'][:100,j,0].mean()/N])
        for j,t,i in np.argwhere(r[:100]>=4):
            rare.append([name[k],panels[j],t+1106,i+1,6-int(r[j,t,i]),int(x['g'][j,t,i] in a['g'][j,t])])
        chunks.append([name[k],*[(r[:100,m:m+50].max(2)>0).mean() for m in [0,50,100]],ret[:100].min(),ret[:100].max(),*[(x['n'][:100,:,j]-a['n'][:100,:,j]).min() for j in range(3)]])
    cols=['방식','반복','기간','시작','끝','묶음','당첨 묶음','당첨률',*grades,'4등 이상 묶음','4등 이상 비율','5등 이상 확률','4등 이상 확률','3등 이상 확률','원본 게임 수 평균','본래 위치의 번호 보존 비율','신규 당첨 묶음','당첨 사라진 묶음','연속 당첨 쌍 평균','최장 미당첨 중앙값','원본 복귀 횟수']
    output('기간별비교.csv',cols,summary)
    output('기본비교.csv',cols,[comparison[k,w] for w in [50,100,150] for k in idlist])
    output('당첨보존.csv',['방식','기간',*[t+' '+g for t in ['기존 A','그대로 보존','사라짐','새 게임에서 당첨'] for g in grades],'보존 4등 이상','기존 4등 이상','보존율'],surv)
    output('유형별보존.csv',['방식','기존 유형','남은 게임 수 평균',*['기존 '+g for g in grades],*['보존 '+g for g in grades]],bytype)
    output('회차별.csv',['방식','회차','당첨 묶음',*grades,'남은 게임 수 평균','평균 당첨 확률'],details)
    output('상위당첨.csv',['방식','시드','회차','게임 순서','등수','기존 A 유지 여부'],rare)
    output('구간별확인.csv',['방식','1106~1155','1156~1205','1206~1255','최소 보존','최대 보존','5등 이상 최소 범위 차이','4등 이상 최소 범위 차이','3등 이상 최소 범위 차이'],chunks)
    output('앞선300회.csv',['방식','시작','끝','보존 게임 수','5등 이상 확률','4등 이상 확률','3등 이상 확률','과거 당첨률',*grades],older)
    comparisons(results)
    save(out/'집계.json',dict(timestamp=clock(time.time()),checks=checks,lock=digest('runs/locked.json'),games=110*150*30*len(idlist),files={str(k):digest(k) for k in out.glob('*.csv')}))
if __name__=='__main__':judge()
