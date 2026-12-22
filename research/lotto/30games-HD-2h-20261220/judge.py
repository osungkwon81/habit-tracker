from loop import *
import numpy as np
import csv
from statistics import NormalDist

out=Path('results')
baseline=['A','H27','H29','D']
new=list(names.values())
ids=baseline+new
flat=lambda k:k+'-고정'
allids=ids+list(map(flat,new))
periods=[50,100,150]
panels=list(range(2001,2017))+list(range(2101,2201))+list(range(3001,3011))
cols=['5등','4등','3등','2등','1등']
fmt=[('g','<u8',(30,)),('n','<i4',(3,))]
hand=np.dtype(fmt+[('pad','<i4')])
orig=np.dtype([('t','<i4'),('p','<i4'),('seed','<u8')]+[(k,hand) for k in ['A','D','H27','H29']])
hd=np.dtype(fmt+[('attempt','<i4'),('speed','<i4')])
assert orig.itemsize==1040 and hd.itemsize==260
main=slice(16,116)
draws=np.loadtxt('draws.tsv',dtype='i4')
assert draws.shape==(1255,8) and np.all(draws[:,0]==np.arange(1,1256))
assert np.all((draws[:,1:]>0)&(draws[:,1:]<=45)) and all(len(set(row))==7 for row in draws[:,1:])

def output(name,headers,rows):
    path=out/name
    if path.exists():
        with path.open(encoding='utf-8-sig') as f:
            assert list(csv.reader(f))==[headers]+[list(map(str,r)) for r in rows],name
        return
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(headers)
        for r in rows:
            assert len(r)==len(headers),(name,r)
            w.writerow(r)

def load_base():
    for l in Path('source.sha256').read_text().splitlines():
        sha,f=l.split()
        assert sha==digest(f),f
    for f,h in read('base/fixed.json')['files'].items():assert h==digest(f),f
    r=np.stack([np.fromfile(f'data/{p}.sample',orig) for p in panels])
    assert r.shape==(126,150) and np.all(r['p']==np.array(panels)[:,None])
    assert np.array_equal(r['t'],np.where(r['p']<2101,955,1106)+np.arange(150))
    old=np.stack([np.fromfile(f'base/X{p}.raw',np.dtype(fmt)).reshape(150,7) for p in panels[16:]])
    for k in ['H27','H29']:
        prev=np.fromfile(f'base/{k}.raw',hand).reshape(142,150)[16:]
        for col in ('g','n'):assert np.array_equal(prev[col],r[k][col])
    for k,j in [('A',0),('D',3)]:
        for col in ('g','n'):assert np.array_equal(old[:, :,j][col],r[k][col][16:])
    return {k:r[k] for k in baseline}

def load_new(ref):
    lock=read('records/locked.json')
    assert digest(slot(4))==lock['selection'] and digest('engine')==lock['engine']
    assert digest('data/past.bin')==lock['history']
    for item in lock['files']:
        k=item['k'];key=names[k];s=item['spec']
        assert s==read(slot(4))['choices'][str(k)]['best']['spec']
        if item['flat']:key=flat(key)
        assert key not in ref and item['sha']==digest(item['file']) and item['summary']==digest(item['log'])
        assert item['audits']==153 and tag(k,s,item['flat'])==Path(item['file']).stem
        x=np.fromfile(item['file'],hd).reshape(126,150)
        assert x['speed'].min()>=-10 and x['speed'].max()<=10 and (not item['flat'] or not x['speed'].any())
        for line,z in zip(Path(item['log']).read_text().splitlines(),[slice(16),main,slice(116,None)]):
            vals=list(map(int,line.split()))
            assert np.array_equal(x['n'][z].sum((0,1)),vals[7:10]) and np.array_equal(ref['A']['n'][z].sum((0,1)),vals[10:13])
            assert (x['attempt'][z]>=3).sum()==vals[6]
        ref[key]=x
    assert list(ref)==allids

def grade(g,first):
    w=draws[first-1:first+149,1:]
    b=np.uint64(1)<<(w.astype(np.uint64)-1)
    win=b[:,:6].sum(1,dtype=np.uint64);bonus=b[:,6]
    match=np.bitwise_count(g&win[None,:,None])
    ranks=np.maximum(match.astype('i2')-2,0)
    ranks+=(match==6)|((match==5)&((g&bonus[None,:,None])>0))
    assert (ranks<=5).all() and ((ranks>0)==(match>=3)).all()
    return ranks

def verify(g,r,first):
    w=draws[first-1:first+149,1:]
    check=r.max(2)>=3
    check[0,:]=True
    check[:,[0,49,50,99,100,149]]=True
    for p,t in np.argwhere(check):
        targets=set(w[t,:6])
        for i,v in enumerate(g[p,t]):
            value=int(v);s=set()
            while value:
                s.add((value&-value).bit_length());value&=value-1
            m=len(s&targets)
            reward=5 if m==6 else 4 if m==5 and w[t,6] in s else max(m-2,0)
            assert len(s)==6 and reward==r[p,t,i]
    return int(check.sum())*30

def prizes(r):return [int((r==d).sum()) for d in range(1,6)]

def audit(key,x,a):
    g=x['g'];old=a['g']
    assert g.max()<(1<<45) and (np.bitwise_count(g)==6).all() and (np.diff(np.sort(g,axis=2),axis=2)>0).all()
    assert (x['n'][:, :,0]<=N).all() and (np.diff(x['n'],axis=2)<0).all() and (x['n']>0).all()
    keep=np.stack([(g==old[:,:,j,None]).any(-1) for j in range(30)],-1)
    if key not in ['D','A']:
        assert (g==old).all()==False and np.array_equal(keep,g==old) and (x['n']>=a['n']).all()
        group=keep.reshape(126,150,3,10)
        assert group.sum(3).min()>=9 and (keep.sum(-1)==int(key[1:3])).all()
        if key.startswith('T27F'):assert group[:,:,:,:5].all()
    return keep

def comparison(res):
    pairs=[(k,j) for k in new for j in baseline+[flat(k)]]
    q=NormalDist()
    count=len(pairs)*2*len(periods)
    rng=np.random.default_rng(2026122016)
    rows=[]
    for w in periods:
        offset=rng.integers(0,w,(10000,w//5,1))
        idx=((offset+np.arange(5))%w).reshape(10000,w)
        for edge in [1,2]:
            x={k:(r[main,-w:].max(2)>=edge).mean(0)*100 for k,r in res.items()}
            for k,j in pairs:
                d=x[k]-x[j]
                diff=d.mean();se=d.std(ddof=1)/math.sqrt(w)
                m=q.inv_cdf(.975)*se;adj=q.inv_cdf(1-.025/count)*se
                lo,hi=np.quantile(d[idx].mean(1),[.025,.975])
                rows.append([w,cols[edge-1]+' 이상',k,j,diff,diff-m,diff+m,diff-adj,diff+adj,lo,hi])
    output('회차차이.csv',['기간','기준','신규','대조','차이 %p','95% 하한','95% 상한',f'{count}개 비교 하한',f'{count}개 비교 상한','5회 구간 재표집 하한','5회 구간 재표집 상한'],rows)

def score(ref,check_only=False):
    with open('base/기본비교.csv',encoding='utf-8-sig') as f:
        previous={(z[0].split()[0],int(z[2])):z for z in list(csv.reader(f))[1:]}
    res={};summary={};extra=[];surv=[];parts=[];types=[];rare=[];details=[];sensitivity=[]
    checks=0;families=['균형형','실험실2','실험실1']
    for key,x in ref.items():
        a=ref['A'];g=x['g'];keep=audit(key,x,a)
        r=np.concatenate([grade(g[:16],955),grade(g[16:],1106)])
        checks+=verify(g[:16],r[:16],955)+verify(g[16:],r[16:],1106)
        res[key]=r;before=res['A']
        for w in periods:
            for group,z,end in [('기본 100개',main,1255),('추가 10개',slice(116,None),1255),('단일 2101',slice(16,17),1255),('이전 16개',slice(16),1104)]:
                s=(z,slice(-w,None));v=r[s];old=before[s];keeporig=keep[s]
                rates=x['n'][s].mean((0,1))/N
                hit=v.max(2)>0;prior=old.max(2)>0
                high=v.max(2)>=2
                paid=prizes(v);left=prizes(old*keeporig);total=prizes(old)
                row=[key,group,w,end-w+1,end,hit.size,hit.sum(),hit.mean(),*paid,high.sum(),high.mean(),*rates,keeporig.sum(2).mean(),(hit&~prior).sum(),(~hit&prior).sum(),sum(paid[1:]),sum(paid[2:])]
                extra.append(row)
                if group!='기본 100개':continue
                summary[key,w]=row
                if key in baseline:
                    prev=previous[key,w]
                    assert int(prev[6])==hit.sum() and list(map(int,prev[8:13]))==paid and int(prev[13])==high.sum()
                    assert np.max(np.abs(rates-np.array(prev[15:18],float)))<1e-10
                assert np.all(np.subtract(paid,left)>=0)
                surv.append([key,w,*total,*left,*np.subtract(total,left),*np.subtract(paid,left),sum(left[1:]),sum(total[1:]),sum(left[1:])/sum(total[1:])])
        for j in range(3):
            s=(main,slice(j*50,j*50+50));v=r[s]
            parts.append([key,1106+50*j,1155+50*j,(v.max(2)>0).sum(),(v.max(2)>0).mean(),*prizes(v),*list(x['n'][s].mean((0,1))/N)])
            s=(main,slice(None),slice(j*10,j*10+10))
            types.append([key,families[j],keep[s].sum(2).mean(),*prizes(before[s]),*prizes(before[s]*keep[s])])
        for j,t,i in np.argwhere(r[main]>=3):
            rare.append([key,panels[j+16],t+1106,i+1,6-int(r[j+16,t,i]),int(g[j+16,t,i] in a['g'][j+16,t])])
        for j in range(150):
            z=r[main,j];details.append([key,j+1106,(z.max(1)>0).sum(),*prizes(z),x['n'][main,j,0].mean()/N])
        if key in new:
            s=x['speed'][main];f=x['attempt'][main]
            for edge in [-1,0,1]:
                m=np.sign(s)==edge
                sensitivity.append([key,edge,m.sum()//100,int((f[m]>=3).sum()),int((r[main][m].max(1)>0).sum()),*prizes(r[main][m])])
    if check_only:return checks
    headers=['방식','반복','기간','시작','끝','묶음','당첨 묶음','당첨률',*cols,'4등 이상 묶음','4등 이상 비율','5등 이상 확률','4등 이상 확률','3등 이상 확률','원본 보존 게임 수','A 대비 당첨 추가 묶음','A 대비 당첨 소실 묶음','4등 이상 게임 수','3등 이상 게임 수']
    output('기본비교.csv',headers,[summary[k,w] for w in periods for k in ids])
    output('반복별비교.csv',headers,extra)
    output('당첨보존.csv',['방식','기간',*[b+' '+c for b in ['기존 A','보존','사라짐','새 당첨'] for c in cols],'보존 4등 이상','기존 4등 이상','보존율'],surv)
    output('구간별비교.csv',['방식','시작','끝','당첨 묶음','당첨률',*cols,'5등 이상 확률','4등 이상 확률','3등 이상 확률'],parts)
    output('유형별보존.csv',['방식','기존 유형','보존 게임 평균',*['기존 '+c for c in cols],*['보존 '+c for c in cols]],types)
    output('상위등수.csv',['방식','시드','회차','게임 순서','등수','기존 A 보존 여부'],rare)
    output('회차별.csv',['방식','회차','당첨 묶음',*cols,'5등 이상 확률'],details)
    output('흐름반영.csv',['방식','D 반영 변화 부호','해당 회차 수','대체안 사용 수','당첨 묶음',*cols],sensitivity)
    ablation=[]
    for k in new:
        for w in periods:
            l=summary[k,w];f=summary[flat(k),w]
            ablation.append([k,w,l[7],f[7],100*(l[7]-f[7]),l[21],f[21],l[21]-f[21],l[15],f[15],100*(l[15]-f[15]),l[16],f[16],100*(l[16]-f[16])])
    output('D효과.csv',['방식','기간','흐름 반영 당첨률','고정 당첨률','당첨률 차이 %p','흐름 반영 4등 이상','고정 4등 이상','4등 이상 차이','흐름 반영 5등 이상 확률','고정 5등 이상 확률','5등 이상 확률 차이 %p','흐름 반영 4등 이상 확률','고정 4등 이상 확률','4등 이상 확률 차이 %p'],ablation)
    comparison(res)
    return checks

def run():
    ref=load_base()
    if '--baseline' in sys.argv:
        print('baseline checks',score(ref,True));return
    load_new(ref)
    checks=score(ref)
    save(out/'집계.json',dict(at=clock(time.time()),games=126*150*30*len(allids),setChecks=checks,lock=digest('records/locked.json'),files={str(f):digest(f) for f in out.glob('*.csv')}))
    print('checked',checks,clock(time.time()))

if __name__=='__main__':run()
