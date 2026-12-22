from search import *
import numpy as np
import csv,math
from statistics import NormalDist
out=Path('results')
baseline=['A','H27','T27 고정','T29 고정']
new=names[:3]
keys=baseline+['HT0']+new
periods=[50,100,150]
panel=list(range(2001,2017))+list(range(2101,2201))+list(range(3001,3011))
sections=[('기본 100개',slice(16,116),1255),('추가 10개',slice(116,None),1255),('확인 16개',slice(16),1104),('단일 2101',slice(16,17),1255)]
main=sections[0][1]
fmt=[('g','<u8',30),('n','<i4',3),('path','<i4')]
hand=np.dtype(fmt);fixed=np.dtype(fmt+[('speed','<i4')])
refdtype=np.dtype([('t','<i4'),('p','<i4'),('seed','<u8'),('a',hand),('h',hand),('t27',hand)])
assert refdtype.itemsize==784 and fixed.itemsize==260 and hand.itemsize==256
draws=np.loadtxt('base/draws.tsv',dtype='<i4')
assert draws.shape==(1255,8) and (draws[:,0]==np.arange(1,1256)).all()
assert draws[:,1:].min()>=1 and draws[:,1:].max()<=45 and all(len(set(row))==7 for row in draws[:,1:])
grades=['5등','4등','3등','2등','1등']

def output(name,fields,rows):
    file=out/name
    if file.exists():
        with file.open(encoding='utf-8-sig') as f:assert list(csv.reader(f))==[fields]+[list(map(str,r)) for r in rows],name
        return
    with file.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fields)
        for line in rows:
            assert len(fields)==len(line),(name,line)
            w.writerow(line)
def loadref():
    for l in Path('source.sha256').read_text().splitlines():
        h,f=l.split();assert digest(f)==h,f
    for f,h in plan['files'].items():assert digest(f)==h,f
    raw=np.fromfile('data/pairs2.bin',refdtype).reshape(126,150)
    assert np.all(raw['p']==np.array(panel)[:,None])
    assert np.all(raw['t']==np.where(raw['p']<2101,955,1106)+np.arange(150))
    r={'A':raw['a'],'H27':np.fromfile('base/H27.raw',hand).reshape(142,150)[16:]}
    for k in ['T27','T29']:
        x=np.fromfile('base/'+k+'.raw',fixed).reshape(126,150)
        assert np.all(x['speed']==0)
        r[k+' 고정']=x
    for col in ['g','n']:
        assert np.array_equal(r['H27'][col],raw['h'][col])
        assert np.array_equal(r['T27 고정'][col],raw['t27'][col])
    return r

def loadnew(ref):
    lock=read('records/locked.json')
    assert lock['program']==digest('engine') and lock['decision']==digest(slot(6))
    for row in lock['files']:
        k=row['k'];s=row['spec'];key=names[k]
        assert row['name']==key and Path(row['file']).stem==label(k,s)
        assert s==(control if k==3 else read(slot(6))['choices'][str(k)]['best']['spec'])
        assert digest(row['file'])==row['sha'] and digest(row['log'])==row['summary']
        x=np.fromfile(row['file'],hand).reshape(126,150)
        stats=list(map(int,Path(row['log']).read_text().split()))
        assert stats[:2]==[152,18900] and x['path'].sum()==stats[3]
        assert (x['n'].sum((0,1))==stats[7:]).all() and (x['n'][:,:,2]==7050).sum()==stats[6]
        ref[key]=x
    assert list(ref)==keys
    # 두 부모 중 3등 이상, 5등 이상, 4등 이상 순서로 비교하는 단순 선택 대조군
    h=ref['H27'];t=ref['T27 고정']
    win=np.zeros(h.shape,bool)
    for col in (1,0,2):
        u=h['n'][:,:,col];v=t['n'][:,:,col];win=(v>u)|((v==u)&win)
    for col in ('n','g'):assert (np.where(win[:,:,None],t[col],h[col])==ref['HT0'][col]).all()
def rank(g,first):
    b=np.uint64(1)<<(draws[first-1:first+149,1:].astype('u8')-1)
    win=b[:,:6].sum(1,dtype='u8');bonus=b[:,-1]
    hits=np.bitwise_count(g&win[None,:,None])
    grade=np.maximum(hits.astype('i2')-2,0)
    grade+=(hits==6)|((hits==5)&((g&bonus[None,:,None])>0))
    assert ((hits>=3)==(grade>0)).all() and grade.max()<=5
    return grade
def verify(g,r,t):
    check=(r.max(2)>=3);check[0]=True;check[:,[0,49,50,99,100,149]]=True
    for p,j in np.argwhere(check):
        target=set(draws[t-1+j,1:7]);bonus=draws[t-1+j,7]
        for i,m in enumerate(g[p,j]):
            v=int(m);balls=set()
            while v:
                balls.add((v&-v).bit_length());v&=v-1
            n=len(balls&target)
            z=5 if n==6 else 4 if n==5 and bonus in balls else max(0,n-2)
            assert len(balls)==6 and z==r[p,j,i]
    return int(check.sum())*30

def count(r):return [int((r==v).sum()) for v in range(1,6)]
def survives(g,old):return np.stack([(g==old[:,:,i,None]).any(2) for i in range(30)],axis=2)
def check(key,x,ref):
    g=x['g'];a=ref['A']['g'];cov=x['n']
    assert g.max()<(1<<45) and (np.bitwise_count(g)==6).all() and (np.diff(np.sort(g,axis=-1),axis=-1)>0).all()
    keep=(g==a)
    assert np.array_equal(keep,survives(g,a))
    assert (cov>=ref['A']['n']).all() and (cov[:,:,2]<=7050).all() and (cov[:,:,1]<=340500).all() and (cov[:,:,0]<=N).all()
    per=keep.reshape(126,150,3,10).sum(-1)
    assert per.min()>=9 and (per.sum(2)==(30 if key=='A' else 29 if key=='T29 고정' else 27)).all()
    if key in new:
        parent='T27 고정' if key=='HT27T' else 'HT0'
        v=ref[parent]['n']
        assert (cov[:,:,2]>=v[:,:,2]).all()
        if key!='HT27B':
            assert np.all((cov[:,:,2]>v[:,:,2])|(cov[:,:,0]>=v[:,:,0]))
        assert np.all((x['path']==1)|np.all(g==ref[parent]['g'],axis=2))
    return keep

def compare(res):
    rng=np.random.default_rng(2026122018);z=NormalDist()
    pairs=[(a,b) for a in new for b in baseline+['HT0']]
    total=len(pairs)*len(periods)*2;rows=[]
    for w in periods:
        idx=((rng.integers(0,w,(10000,w//5,1))+np.arange(5))%w).reshape(10000,w)
        for v in [1,3]:
            rates={k:(r[main,-w:].max(2)>=v).mean(0)*100 for k,r in res.items()}
            for k,b in pairs:
                d=rates[k]-rates[b]
                mean=d.mean();se=d.std(ddof=1)/math.sqrt(w)
                m=z.inv_cdf(.975)*se;n=z.inv_cdf(1-.025/total)*se
                lo,hi=np.quantile(d[idx].mean(1),[.025,.975])
                rows.append([k,b,w,grades[v-1]+' 이상',mean,mean-m,mean+m,mean-n,mean+n,lo,hi])
    output('회차차이.csv',['결합안','대조','기간','등수','차이 %p','95% 하한','95% 상한',f'{total}개 비교 하한',f'{total}개 비교 상한','5회 블록 하한','5회 블록 상한'],rows)

def evaluate(ref,checkbases=False):
    with open('base/반복별비교.csv',encoding='utf-8-sig') as f:
        prev={(r[0].replace('-고정',' 고정'),r[1],int(r[2])):r for r in list(csv.reader(f))[1:]}
    res={};checks=0;summary={};extra=[];rare=[];retain=[];seg=[];detail=[];origins=[];removed=[]
    a=ref['A']['g']
    for key,x in ref.items():
        g=x['g'];keep=check(key,x,ref)
        r=np.concatenate([rank(g[:16],955),rank(g[16:],1106)])
        res[key]=r;before=res['A']
        checks+=verify(g[:16],r[:16],955)+verify(g[16:],r[16:],1106)
        fromh=survives(ref['H27']['g'],g)&~keep
        fromt=survives(ref['T27 고정']['g'],g)&~keep
        if key=='HT27T':assert fromt.any(2).all()
        if key=='HT27B':assert ((x['path']==0)|(fromh.any(2)&fromt.any(2))).all()
        for w in periods:
            for lab,sl,end in sections:
                s=(sl,slice(-w,None));v=r[s];u=before[s]
                hit=v.max(2)>0;old=u.max(2)>0;high=v.max(2)>=3
                paid=count(v);rates=x['n'][s].mean((0,1))/N
                row=[key,lab,w,end-w+1,end,hit.size,int(hit.sum()),hit.mean(),*paid,sum(paid[1:]),sum(paid[2:]),high.sum(),high.mean(),*rates,(x['n'][s][:,:,2]==7050).sum(),int((hit&~old).sum()),int((~hit&old).sum()),keep[s].sum(2).mean(),(v>0).mean()]
                if key in baseline and lab!='확인 16개':
                    p=prev[key,lab,w]
                    assert int(p[6])==hit.sum() and list(map(int,p[8:13]))==paid
                    assert abs(np.array(p[15:18],float)-rates).max()<1e-10
                if lab=='기본 100개':
                    summary[key,w]=row
                    preserved=count(u*keep[s])
                    retain.append([key,w,*preserved,*np.subtract(count(u),preserved),*np.subtract(paid,preserved),sum(preserved[2:]),sum(paid[2:])-sum(preserved[2:])])
                extra.append(row)
        for j in range(3):
            s=(main,slice(50*j,50*j+50));v=r[s]
            seg.append([key,1106+50*j,1155+50*j,(v.max(2)>0).mean(),*count(v),*list(x['n'][s].mean((0,1))/N)])
        for j in range(150):
            v=r[main,j];detail.append([key,1106+j,(v.max(1)>0).sum(),*count(v),*list(x['n'][main,j].mean(0)/N)])
        for p,t,i in np.argwhere(r[main]>=3):
            loc=p+16,t,i
            rare.append([key,2101+p,1106+t,i+1,6-int(r[loc]),int(keep[loc]),int(fromh[loc]),int(fromt[loc])])
        if key in new+['HT0']:
            h=fromh[main];t=fromt[main]
            origins.append([key,int(x['path'][main].sum()),int((~x['path'][main].astype(bool)).sum()),h.sum(),t.sum(),(h&t).sum(),(~(h|t|keep[main])).sum(),(h.any(2)&t.any(2)).sum()])
            for parent in baseline:
                one=(r[main].max(2)>0).sum(0).astype(int)-(res[parent][main].max(2)>0).sum(0).astype(int)
                top=(r[main]>=3).sum((0,2))-(res[parent][main]>=3).sum((0,2))
                removed.append([key,parent,one.sum(),one.sum()-one.max(),one.sum()-one.min(),top.sum(),top.sum()-top.max(),top.sum()-top.min()])
    if checkbases:return checks
    headers=['방식','시드','기간','시작','끝','묶음','당첨 묶음','당첨률',*grades,'4등 이상 게임','3등 이상 게임','3등 이상 묶음','3등 이상 묶음 비율','5등 이상 계산 확률','4등 이상 계산 확률','3등 이상 계산 확률','3등 이상 범위 최대 도달 수','기존 대비 신규 당첨','기존 대비 당첨 소실','원본 보존 평균','게임당 당첨률']
    output('기본비교.csv',headers,[summary[k,w] for w in periods for k in keys])
    output('반복별비교.csv',headers,extra)
    output('당첨보존.csv',['방식','기간',*[t+' '+g for t in ['보존','소실','신규'] for g in grades],'3등 이상 보존','3등 이상 신규'],retain)
    output('상위등수.csv',['방식','시드','회차','게임 순서','등수','A 원형','H27 교체 게임','T27 고정 교체 게임'],rare)
    output('구간별.csv',['방식','시작','끝','당첨률',*grades,'5등 이상 확률','4등 이상 확률','3등 이상 확률'],seg)
    output('회차별.csv',['방식','회차','당첨 묶음',*grades,'5등 이상 확률','4등 이상 확률','3등 이상 확률'],detail)
    output('결합내역.csv',['방식','새 결합 사용','부모안 사용','H27 교체 게임 사용','T27 고정 교체 게임 사용','양쪽 교체 공통 게임','새로 만든 게임','두 부모 교체 게임 모두 사용한 묶음'],origins)
    output('한회차제외.csv',['방식','비교 대상','당첨 묶음 차이','한 회차 제외 최소','한 회차 제외 최대','3등 이상 게임 차이','한 회차 제외 최소','한 회차 제외 최대'],removed)
    compare(res)
    return checks

def judge():
    ref=loadref()
    if '--baseline' in sys.argv:
        print('base checks',evaluate(ref,True));return
    loadnew(ref)
    checks=evaluate(ref)
    save(out/'집계.json',dict(at=clock(time.time()),lock=digest('records/locked.json'),individualChecks=checks,graded=126*150*30*len(keys),files={str(f):digest(f) for f in out.glob('*.csv')}))
    print('graded',clock(time.time()),checks)
if __name__=='__main__':judge()
