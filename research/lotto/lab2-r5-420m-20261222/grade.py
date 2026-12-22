from study import *
import math,csv
import numpy as np
from statistics import NormalDist
out=Path('results')
ff=np.dtype([('t','<i4'),('p','<i4'),('seed','<u8'),('one','<u8',10),('three','<u8',10),('old','<u8',10),('fixed','<i4'),('own','<i4'),('union','<i4'),('upper','<i4')])
result=np.dtype([('g','<u8',10),('own','<i4'),('union','<i4'),('upper','<i4'),('high','<i4'),('kept','<i4'),('pad','<i4')])
assert ff.itemsize==272 and result.itemsize==104

periods=[50,100,150]
panel=list(range(2001,2017))+list(range(2101,2201))+list(range(3001,3011))+list(range(61001,61033))
sections=[('기본 100개',slice(16,116),1255),('단일 2101',slice(16,17),1255),('보조 10개',slice(116,126),1255),('새 32개',slice(126,None),1255),('이전 16개',slice(16),1104)]
main=sections[0][1]
grades=['5등','4등','3등','2등','1등']
draws=np.loadtxt('draws.tsv',dtype='<i4')
assert draws.shape==(1255,8) and (draws[:,0]==np.arange(1,1256)).all()
assert draws[:,1:].min()>=1 and draws[:,1:].max()<=45 and all(len(set(row))==7 for row in draws[:,1:])
def output(name,fields,rows):
    path=out/name
    if path.exists():
        with path.open(encoding='utf-8-sig') as f:assert list(csv.reader(f))==[fields]+[list(map(str,z)) for z in rows],name
        return
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fields)
        for r in rows:
            assert len(r)==len(fields),(name,len(r),len(fields))
            w.writerow(r)
def rank(g,t):
    b=np.uint64(1)<<(draws[t-1:t+149,1:].astype('u8')-1)
    win=b[:,:6].sum(1,dtype='u8')
    m=np.bitwise_count(g&win[None,:,None])
    r=np.maximum(m.astype('i2')-2,0)
    r+=(m==6)|((m==5)&((g&b[None,:,6,None])>0))
    assert ((m>=3)==(r>0)).all() and r.max()<=5
    return r
def verify(g,r,t):
    mask=r.max(2)>=3;mask[0]=True;mask[:,[0,49,50,99,100,149]]=True
    for p,j in np.argwhere(mask):
        goal=set(draws[t-1+j,1:7]);bonus=draws[t-1+j,7]
        for i,v in enumerate(g[p,j]):
            u=int(v);balls=set()
            while u:balls.add((u&-u).bit_length());u&=u-1
            m=len(balls&goal)
            score=5 if m==6 else 4 if m==5 and bonus in balls else max(m-2,0)
            assert len(balls)==6 and r[p,j,i]==score
    return int(mask.sum())*g.shape[2]
def gradeset(g):
    r=np.concatenate([rank(g[:16],955),rank(g[16:],1106)])
    n=verify(g[:16],r[:16],955)+verify(g[16:],r[16:],1106)
    return r,n
def prizes(r):return [int((r==j).sum()) for j in range(1,6)]



refid='R5-F52-6A'
def pinned():
    plan=read('records/plan.json');leaders=read('records/leaders.json')
    assert time.time()>=plan['end']
    for group in [plan['files'],leaders['history'],read('base/inputs.json'),read('base/analysis.json')]:
        for p,h in group.items():assert digest(p)==h,p
    snapshot=read('records/boards.json')
    assert digest('records/leaders.json')==snapshot['config']
    files=snapshot['items']
    assert [x['case'] for x in files]==[refid]+[leaders['leaders'][k]['case'] for k in letters]
    for x in files:
        assert digest(x['path'])==x['sha'] and digest(x['log'])==x['check']
    return files
def lock(files):
    verdict={}
    for item in files:
        key=item['case']
        x=np.fromfile(item['path'],result,count=2400).reshape(16,150)
        r=rank(x['g'],955)
        parts=[r[:,j:j+50,:].max(2) for j in (0,50,100)]
        h=[int((row>0).sum()) for row in parts];u=[int((row>=2).sum()) for row in parts]
        rate,low,high,score=metrics(h,u,2400)
        if key==refid:base=rate,high
        verdict[key]=dict(case=key,rate=rate,low=low,high=high,score=score,hits=h,upper=u,passes=bool(rate>=base[0] and high>=base[1]),grades=prizes(r),own=x['own'].mean()*100/N,full=x['union'].mean()*100/N)
    best=max((v for k,v in verdict.items() if k!=refid),key=priority)
    config=dict(best=best['case'],review=verdict,configs=digest('records/boards.json'))
    if not Path('records/locked.json').exists():
        save('records/locked.json',dict(at=clock(time.time()),**config))
    else:
        orig=read('records/locked.json')
        for key,v in config.items():assert v==orig[key]
    print('locked',clock(time.time()),best,flush=True)
def data():
    snapshots=pinned();lock(snapshots)
    a=np.fromfile('data/set2.bin',ff).reshape(126,150)
    assert np.all(a['p']==np.array(panel[:126])[:,None])
    assert np.all(a['t']==np.where(a['p']<2101,955,1106)+np.arange(150))
    assert np.array_equal(a['seed'],(0x4449524543543235+a['p'].astype('u8')*0x1D2BA63)^(a['t'].astype('u8')*1000003))
    a=np.concatenate([a,a[16:48].copy()])
    a['p'][126:]=np.array(panel[126:])[:,None]
    a['seed'][126:]=(0x4449524543543235+a['p'][126:].astype('u8')*0x1D2BA63)^(a['t'][126:].astype('u8')*1000003)
    boards={}
    for v in snapshots:
        key=v['case'];x=np.fromfile(v['path'],result).reshape(158,150)
        audit=list(map(int,Path(v['log']).read_text().split()))
        assert audit[3:6]==[int(x[col].sum()) for col in ('kept','own','union')]
        assert x['own'].max()<=1875065 and x['high'].max()<=7050 and x['upper'].max()<=340500
        full=np.concatenate([a['one'],a['three'],x['g']],axis=-1)
        assert full.max()<1<<45 and np.all(np.bitwise_count(full)==6) and (np.diff(np.sort(full,axis=2),axis=2)>0).all()
        if key==refid:
            assert np.array_equal(a['old'][:126],x['g'][:126])
            for name in ['own','union','upper']:assert np.array_equal(a[name][:126],x[name][:126])
            a['old'][126:]=x['g'][126:]
        else:
            v0=read('records/leaders.json')['leaders'][key[0]]
            assert bank(key[0])[key]==v0['spec'] and np.all(x['kept']==v0['spec'][1])
        assert np.array_equal((x['g'][:,:,:,None]==a['old'][:,:,None,:]).any(3).sum(2),x['kept'])
        for j in range(1,10):assert np.bitwise_count(x['g'][:,:,:j]&x['g'][:,:,j,None]).max()<=1
        boards[key]=x
    return a,boards
def record():
    rows=[];seen=set();allbest={};stock={k:bank(k) for k in letters}
    for i in range(1,15):
        info=read(slot(i));ns={};waves=[]
        for prefix,key,n in [('scan','scan','scanned'),('review','review','checked')]:
            p=f'records/{prefix}{i}.jsonl';assert digest(p)==info[key]
            count=0
            for line in open(p):
                x=json.loads(line);cid=x['case'];count+=1
                assert stock[cid[0]][cid]==x['spec']
                if prefix=='scan':
                    assert cid not in seen;seen.add(cid);ns[cid[0]]=ns.get(cid[0],0)+1
                else:
                    assert cid in seen
                    waves.append(x);name=cid[0]
                    if name not in allbest or priority(x)>priority(allbest[name]):allbest[name]=x
            assert count==info[n]
        assert max(waves,key=priority)==info['wave'] and allbest==info['leaders']
        b=info['best'];assert b==max(allbest.values(),key=priority)
        rows.append([i,info['at'][11:19],info['branch'],info['local'] or '-',info['scanned'],info['unique'],info['checked'],info['wave']['case'],b['case'],b['rate'],b['high'],b['score'],info['gain'],'종료' if i==14 else '일부 조정' if info['improved'] else '방향 전환',*[ns.get(k,0) for k in letters]])
    output('점검.csv',['구간','시각','방향','추가 조정','탐색 수','새 구성 수','재비교 수','구간 우수','누적 우수','재비교 자체 %','재비교 4등 이상 %','점수','개선 폭','다음 단계',*letters],rows)
def baseline():
    old={}
    for name,k in [('실험실별','실험실2 R5'),('세방식합산','현행')]:
        with open('base/'+name+'.csv',encoding='utf-8-sig') as f:
            for x in csv.reader(f):
                if x[0]==k:old[name,x[1],int(x[2])]=x
    return old
def ci(rows,k,t,w,mask,ref):
    d=(mask[main,-w:].mean(0)-ref[main,-w:].mean(0))*100
    mean=d.mean();se=d.std(ddof=1)/math.sqrt(w);q=NormalDist()
    base=q.inv_cdf(.975)*se;correct=q.inv_cdf(1-.025/126)*se
    rng=np.random.default_rng(22162+w)
    idx=((rng.integers(0,w,(10000,w//5,1))+np.arange(5))%w).reshape(10000,w)
    lo,hi=np.quantile(d[idx].mean(1),[.025,.975])
    rows.append([k,t,w,mean,mean-base,mean+base,mean-correct,mean+correct,lo,hi,(d.sum()-d.max())/(w-1),(d.sum()-d.min())/(w-1)])
def grade():
    a,boards=data();record();old=baseline()
    first,checks=gradeset(a['one']);second,n=gradeset(a['three']);checks+=n
    fixed=np.concatenate([first,second],axis=2);basehit=fixed.max(2)>0
    details=[];each=[];upper=[];intervals=[];blocks=[];single=[];stats=[];ref={};retention=[]
    for k,x in boards.items():
        r,n=gradeset(x['g']);checks+=n
        hit=r.max(2)>0;four=r.max(2)>=2;solo=hit&~basehit;union=hit|basehit
        assert np.array_equal(union.astype(int),solo.astype(int)+basehit)
        full=np.concatenate([fixed,r],axis=2)
        if k==refid:original=r
        else:
            remains=(a['old'][main,:,:,None]==x['g'][main,:,None,:]).any(3)
            incoming=~(x['g'][main,:,:,None]==a['old'][main,:,None,:]).any(3)
            for j in range(1,6):
                before=int((original[main]==j).sum());stay=int(((original[main]==j)&remains).sum())
                new=int(((r[main]==j)&incoming).sum());after=int((r[main]==j).sum())
                assert after==stay+new
                retention.append([k,6-j,before,stay,before-stay,new,after])
        for title,mask in [('자체',hit),('4등 이상',four),('합산',union)]:
            if k==refid:ref[title]=mask
            else:
                for w in periods:ci(intervals,k,title,w,mask,ref[title])
        for w in periods:
            for group,z,end in sections:
                ix=z,slice(-w,None);pp=prizes(r[ix]);allprizes=prizes(full[ix])
                me=hit[ix];u=union[ix];s=solo[ix];f=four[ix]
                if k==refid and group!='새 32개':
                    a0=old['실험실별',group,w];b0=old['세방식합산',group,w]
                    assert pp==list(map(int,a0[9:14])) and int(a0[6])==me.sum() and int(b0[4])==u.sum()
                    assert list(map(int,b0[8:13]))==allprizes and float(b0[6])==s.sum()/len(s)
                base=ref['자체'][ix]
                extra=[int((me&~base).sum()),int((~me&base).sum())]
                details.append([k,group,w,end-w+1,end,me.size,me.sum(),100*me.mean(),*pp,sum(pp[1:]),sum(pp[2:]),100*f.mean(),s.sum()/len(s),u.sum(),100*u.mean(),*allprizes,x['kept'][ix].mean(),*[100*x[c][ix].mean()/N for c in ['own','union','upper','high']],*extra])
                if group=='기본 100개':stats.append(details[-1])
        for j in range(3):
            ix=main,slice(50*j,50*j+50)
            blocks.append([k,1106+50*j,1155+50*j,100*hit[ix].mean(),100*four[ix].mean(),solo[ix].sum()/100,100*union[ix].mean(),*prizes(r[ix])])
        for j in range(150):
            ix=main,j
            each.append([k,j+1106,hit[ix].sum(),solo[ix].sum(),union[ix].sum(),*prizes(r[ix])])
            if solo[16,j]:single.append([k,2101,j+1106,*prizes(r[16,j])])
        for p,j,i in np.argwhere(r>=3):
            m=x['g'][p,j,i]
            upper.append([k,panel[p],int(a['t'][p,j]),i+1,6-int(r[p,j,i]),'기존 유지' if m in a['old'][p,j] else '신규',int(solo[p,j])])
    cols=['설정','시드','기간','시작','마지막','묶음','당첨 묶음','자체 %',*grades,'4등 이상','3등 이상','4등 이상 %','단독 평균','합산 묶음','합산 %',*['합산 '+g for g in grades],'유지 수 평균','자체 계산 %','합산 계산 %','합산 계산 4등 이상 %','합산 계산 3등 이상 %','추가 당첨 묶음','놓친 당첨 묶음']
    output('등수별유지.csv',['설정','등수','기존','유지','탈락','신규','최종'],retention)
    output('기본비교.csv',cols,stats)
    output('보조비교.csv',cols,details)
    output('구간별.csv',['설정','시작','끝','자체 %','4등 이상 %','단독 평균','합산 %',*grades],blocks)
    output('회차별.csv',['설정','회차','자체','단독','합산',*grades],each)
    output('단독2101.csv',['설정','시드','회차',*grades],single)
    output('상위당첨.csv',['설정','시드','회차','게임','등수','출처','단독 여부'],upper)
    output('회차차이.csv',['설정','지표','기간','차이 %p','95% 하한','95% 상한','126개 보정 하한','126개 보정 상한','5회 재표집 하한','5회 재표집 상한','1회 제외 최소','1회 제외 최대'],intervals)
    save(out/'집계.json',dict(at=clock(time.time()),checks=checks,files={str(f):digest(f) for f in out.glob('*.csv')}))
    for row in stats:
        if row[2]==150 and row[0] in [refid,read('records/locked.json')['best']]:print(row[0],*[round(float(t),4) for t in row[7:19]])
    print('checks',checks)
if __name__=='__main__':grade()
