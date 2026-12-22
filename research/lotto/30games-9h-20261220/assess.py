from cycles import *
import numpy as np
from statistics import NormalDist
from itertools import combinations
out=Path('results')
names=['A 기존 3 × 10','B 신규 포함 6 × 5','C 기존 3 × 10 재조정','D 신규 포함 6 × 5 재조정','E 30게임 직접 설계','F 균등 무작위','G 독립 6+4 세 묶음','H 내부 중복 없는 5게임 여섯 묶음']
ids=list(range(2101,2201))+list(range(3001,3011))
names.append('I 원본에서 5게임 재선택')
dtype=np.dtype([('g','<u8',(30,)),('n','<i4',(3,))])
def export(f,head,lines):
    with (out/f).open('x',encoding='utf-8-sig',newline='') as dest:
        w=csv.writer(dest);w.writerow(head)
        for row in lines:
            assert len(row)==len(head),(f,len(row),len(head))
            w.writerow(row)
def load(folder,panels,first):
    a=np.stack([np.fromfile(folder/f'X{p}.raw',dtype=dtype).reshape(150,7) for p in panels])
    e=np.stack([np.fromfile(folder/f'E{p}.raw',dtype=dtype).reshape(150,1) for p in panels])
    z=np.concatenate([a[:,:,:4],e,a[:,:,4:]],axis=2)
    if first==1106:
        keep=np.stack([np.fromfile(out/'extras'/f'I{p}.raw',dtype=dtype).reshape(150,1) for p in panels])
        z=np.concatenate([z,keep],axis=2)
        assert np.array_equal(z['g'][:,:,8,15:],z['g'][:,:,1,15:])
        for k in range(3):
            assert np.all((z['g'][:,:,8,k*5:k*5+5,None]==z['g'][:,:,0,None,k*10:k*10+10]).any(-1))
    g=z['g'];counts=z['n']
    assert np.all(np.bitwise_count(g)==6) and g.max()<(1<<45) and np.all(np.diff(np.sort(g,axis=3),axis=3)!=0)
    assert counts.min()>=30 and np.all(counts[:,:,:,0]>=counts[:,:,:,1]) and np.all(counts[:,:,:,1]>=counts[:,:,:,2])
    assert np.all(counts[:,:,4]==counts[0,0,4])
    for j,p in enumerate(panels):
        source=np.loadtxt('input/'+str(p)+'.tsv',dtype='<u8')
        assert np.all(source[:,0]==np.arange(first,first+150)) and np.all(source[:,1]==p)
        assert np.array_equal(source[:,3:33],g[j,:,0])
    assert np.array_equal(g[:,:,1,:15],g[:,:,0].reshape(len(panels),150,3,10)[:,:,:,:5].reshape(len(panels),150,15))
    return g,counts
def payout(g,first):
    r=np.loadtxt('draws.tsv',dtype='i4')[first-1:first+149]
    assert len(r)==150 and np.all(r[:,0]==np.arange(first,first+150))
    m=np.uint64(1)<<(r[:,1:].astype('u8')-1)
    main=m[:,:6].sum(1,dtype='u8')
    bonus=m[:,6];n=np.bitwise_count(g&main[None,:,None,None])
    b=(g&bonus[None,:,None,None])>0
    won=np.stack([(k.sum(-1)) for k in (n==3,n==4,(n==5)&~b,(n==5)&b,n==6)],axis=-1)
    assert np.array_equal(won.sum(-1),(n>=3).sum(-1))
    # Recompute all prizes by searching sorted lists of six integers, independently of the bit-count grading.
    for j in range(len(g)):
        for i in range(0,150):
            main_set={int(u) for u in r[i,1:7]};plus=int(r[i,7])
            for a,games in enumerate(g[j,i]):
                if not (j==0 or i in (0,49,50,99,100,149) or won[j,i,a,2:].sum()):continue
                v=[0]*5
                for key in games:
                    x=int(key);members=set()
                    while x:
                        members.add((x&-x).bit_length());x&=x-1
                    assert len(members)==6
                    k=len(main_set&members)
                    if k>=3:v[4 if k==6 else 3 if k==5 and plus in members else k-3]+=1
                assert v==won[j,i,a].tolist()
    return won
def longest(h):
    q=np.zeros((h.shape[0],h.shape[2]),dtype=int);best=q.copy()
    for k in range(h.shape[1]):
        q=(q+1)*h[:,k,:];best=np.maximum(q,best)
    return best
def outputs(g,n,won):
    base=['방식','시드','기간','시작','끝','총 묶음','당첨 묶음','당첨률','5등','4등','3등','2등','1등','당첨 게임 합계','게임당 당첨 비율','4등 이상 묶음','4등 이상 비율','연속 당첨 쌍','최장 연속 당첨 중앙값','최장 연속 미당첨 중앙값','최장 연속 미당첨 최대','정확한 5등 이상 확률 평균','정확한 4등 이상 확률 평균','정확한 3등 이상 확률 평균','정확한 1등 확률']
    rows=[];details=[];panels=[];combos=[];unseen=[]
    for label,idx in [('기본 100개',slice(0,100)),('첫 고정 2101',slice(0,1)),('추가 10개',slice(100,110))]:
        for width in [50,100,150]:
            z=won[idx,-width:];scope=n[idx,-width:]/N
            hit=z.sum(-1)>0;four=z[:,:,:,1:].sum(-1)>0;cnt=z.shape[0]*width
            prizes=z.sum((0,1));pairs=(hit[:,1:]&hit[:,:-1]).sum((0,1))
            yes=longest(hit);no=longest(~hit)
            for k,name in enumerate(names):
                success=hit[:,:,k].sum();up=four[:,:,k].sum()
                rows.append([name,label,width,1256-width,1255,cnt,success,success/cnt,*prizes[k],prizes[k].sum(),prizes[k].sum()/(30*cnt),up,up/cnt,pairs[k],np.median(yes[:,k]),np.median(no[:,k]),no[:,k].max(),*scope[:,:,k].mean((0,1)),30/N])
                if label!='기본 100개':continue
                for j,p in enumerate(ids[:100]):panels.append([name,width,p,hit[j,:,k].sum(),four[j,:,k].sum(),yes[j,k],no[j,k],*z[j,:,k].sum(0)])
    for t in range(150):
        for i,k in enumerate(names):
            a=won[:100,t,i]
            details.append([1106+t,k,(a.sum(-1)>0).sum(),*a.sum(0),n[:100,t,i,0].mean()/N])
    for j,t,k,r in np.argwhere(won[:100,:,:,3:]>0):
        unseen.append([names[k],ids[j],t+1106,2-r,int(won[j,t,k,r+3])])
    for i,k in enumerate(names):
        x=g[:100,:,i]
        overlaps=np.zeros(x.shape[:2],dtype=int);same=np.zeros_like(overlaps)
        ref=g[:100,:,1 if i in (3,8) else 0]
        for u in range(30):
            if u:overlaps+=(np.bitwise_count(x[:,:,u,None]&x[:,:,:u])>=2).sum(2)
            same+=(ref==x[:,:,u,None]).any(-1)
        y=won[:100,:,i].sum(-1)
        freq=np.zeros(x.shape[:2],dtype=float)
        for b in range(45):
            freq+=(((x&(1<<b))!=0).sum(2)-4)**2
        combos.append([k,overlaps.mean(),same.mean(),np.sqrt(freq.mean()/45),*[(y[:,s:s+50]>0).mean() for s in (0,50,100)],(y>1).sum(),n[:100,:,i,0].min()/N,n[:100,:,i,0].max()/N])
    export('기간별비교.csv',base,rows)
    export('핵심비교.csv',base,rows[:3*len(names)])
    export('회차별비교.csv',['회차','방식','100개 중 당첨 묶음','5등','4등','3등','2등','1등','정확한 확률 평균'],details)
    export('시드별비교.csv',['방식','기간','시드','당첨 회차','4등 이상 회차','최장 연속 당첨','최장 연속 미당첨','5등','4등','3등','2등','1등'],panels)
    export('상위당첨.csv',['방식','시드','회차','등수','게임 수'],unseen)
    export('묶음분석.csv',['방식','공통 번호 2개 이상인 게임 쌍 평균','기존 A와 동일한 게임 수 평균(D와 I는 B 기준)','번호별 사용 횟수의 표준편차','1106~1155','1156~1205','1206~1255','여러 게임 동시 당첨 묶음 수','최소 이론 당첨률','최대 이론 당첨률'],combos)
def intervals(won):
    rng=np.random.default_rng(9052901);rows=[]
    m=NormalDist()
    for w in [50,100,150]:
        v=(won[:100,-w:,:6].sum(-1)>0).mean(0)*100
        starts=rng.integers(0,w,(10000,w//5,1))
        indices=((starts+np.arange(5))%w).reshape(10000,w)
        for i,j in combinations(range(6),2):
            diff=v[:,j]-v[:,i];se=diff.std(ddof=1)/math.sqrt(w)
            mu=diff.mean();q=m.inv_cdf(.975)*se;adj=m.inv_cdf(1-.025/45)*se
            lo,hi=np.quantile(diff[indices].mean(1),[.025,.975])
            rows.append([w,names[j],names[i],mu,mu-q,mu+q,mu-adj,mu+adj,lo,hi,int((diff>0).sum()),int((diff==0).sum()),int((diff<0).sum())])
    export('회차차이.csv',['기간','방식','기준','차이 %p','95% 하한','95% 상한','45개 보정 하한','45개 보정 상한','5회 블록 하한','5회 블록 상한','우세','동률','열세'],rows)
def assess():
    assert item(18).is_file()
    for a in ['X','E','I']:
        for k,v in fromfile(f'records/blind{a}.json')['files'].items():assert sha(k)==v
    g,n=load(out/'boards',ids,1106);won=payout(g,1106)
    assert n[0,0,4,0]==fromfile(item(18))['arms']['E']['winner']['area']
    outputs(g,n,won);intervals(won)
    save(out/'분석기록.json',dict(end=stamp(time.time()),inputs=sha('input.sha256'),grades=won.shape,games=g.size,rows=len(list((out/'boards').glob('*.raw'))),tables={str(f):sha(f) for f in out.glob('*.csv')}))
if __name__=='__main__':assess()
