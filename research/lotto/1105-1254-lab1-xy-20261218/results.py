from test_rules import *
import runpy
_mod=runpy.run_path("freeze.py",run_name="xyfreezer")
getplan,capture,primarySet,cards=(_mod[k] for k in ("getplan","capture","primarySet","cards"))
def wait_chosen():
    while not (out/'후보확정.json').exists():
        if time.time()>1797598235:raise TimeoutError('candidate')
        time.sleep(4)
    return getplan()
def tagof(k):return {base[0]:'10',base[1]:'W',base[2]:'X',base[3]:'X'}.get(k,k[0])
def rawtable(plan,i):
    ref=load('ref',i)
    seq=groups[i]
    summ={};expanded=[]
    def add(tag,r,z):
        assert r.shape==(len(seq),150)
        v=dict(mean=r.mean(),sd=r.std(),sdDraw=r.mean(0).std(ddof=1),low=r.min(),high=r.max(),mean50=r[:,100:].mean(),mean100=r[:,50:].mean(),theory=None,degree=None,reserve=None)
        if z is not None:
            variance=z['second']/N-mu**2
            v.update(theory=np.sqrt(variance.mean()),degree=np.sqrt(z['usage'].mean()/45),reserve=z['keep'].mean())
        summ[tag]=v
        for t in range(150):expanded.append([tag,t+1105,r[:,t].mean(),r[:,t].std(),r[:,t].min(),r[:,t].max(),np.sqrt(variance[:,t].mean()) if z is not None else ''])
    def raw(tag):
        a=[]
        for p in seq:
            f=Path('runs')/tag/f'{p}.raw'
            assert sha(f)==read(f.with_suffix('.json'))['scores']
            a.append(np.fromfile(f,'i4').reshape(150,-1,5))
        return np.stack(a)
    legacy=[]
    for p in seq:
        original=np.loadtxt(cov/('extra' if i else '')/f'fixed/{p}.tsv',dtype='u8')
        assert original.shape==(150,45) and np.array_equal(original[:,0],np.arange(1105,1255))
        legacy.append(original[:,-4:].sum(-1))
    add('10',np.stack(legacy),None)
    w=raw('ref').sum(-1)
    for j,k in enumerate(['W','X','Y0']):add(k,w[:,:,j],ref[:,:,j])
    part=['main','extra'][i]
    for j,k in enumerate(['X','Y']):
        last=read(pool/'결과/원본편차점검.json')[part][k]
        assert np.allclose([last['mean'],last['sd']],[w[:,:,1+j].mean(),w[:,:,1+j].std()])
    for p in seq:
        assert read(f'runs/Y/{p}.json')['pool'][0]==read(f'runs/ref/{p}.json')['pool'][2]
    for k in plan['tags']:
        z=load(k,i)['basis']
        r=raw(k)[:,:,0].sum(-1)
        if k=='Y':assert np.array_equal(r,w[:,:,2]) and np.array_equal(z['hash'],ref[:,:,2]['hash'])
        add(k,r,z)
        if i==0:assert abs(summ[k]['theory']-plan['dev'][k])<1e-10
    pre=['','추가'][i]
    table(pre+'원본',['원본 평균 표준편차 회차평균간표준편차 최소 최대 최근50 최근100 이론표준편차 번호사용표준편차 선확보평균'.split()]+[[k,*r.values()] for k,r in summ.items()])
    table(pre+'원본회차',['원본 회차 평균 표준편차 최소 최대 이론표준편차'.split()]+expanded)
    return summ
def score(plan,i):
    seq=groups[i];n=len(seq);pre=['','추가'][i]
    keys=capture(plan);s,z=cards(keys,i);g=z['g']
    tr=old.truth()
    gr=grade(g,tr)
    fixed=(np.bitwise_count(s['anchor']&tr[None,:,0,None])>=3).any(-1)
    win=gr.sum(-1)>0
    single=win&~fixed[:,:,None];comb=win|fixed[:,:,None]
    assert np.array_equal(comb,single|fixed[:,:,None])
    val=z['v'].astype('i8');x1=val[:,:,3];x10=val[:,:,2]
    ref=old.summary(['main','extra'][i])['details']
    oldraw=rawtable(plan,i)
    data={};rows=[];solo=[];times=[];pairs=[];seedrows=[];core=[];rounds=[]
    for j,k in enumerate(keys):
        x=val[:,:,j];ok=win[:,:,j];u=single[:,:,j];joint=comb[:,:,j]
        lift=x-x1
        pair={}
        dif=np.diff(x,axis=1);up=(dif>0).all(-1)
        cum=x.cumsum(1);upcum=(cum[:,1:]*np.arange(1,150)[None,:,None]>cum[:,:-1]*np.arange(2,151)[None,:,None]).all(-1)
        v=dict(mean=x.mean((0,1))*100/N,delta=lift.mean((0,1))*100/N,delta10=(x-x10).mean((0,1))*100/N,up=up.sum(),when=up.mean()*100,upcum=upcum.mean()*100,good=(lift>=0).all(-1).sum(),both=(lift>0).all(-1).sum(),improvedSeeds=(lift.mean(1)>0).all(1).sum(),same=np.all(np.sort(g[:,:,j],axis=-1)==np.sort(g[:,:,3],axis=-1),axis=-1).sum(),bins={},ci={})
        if j<4:assert np.allclose(v['mean'],ref[k]['mean'],rtol=0,atol=1e-10)
        if j>=4 and not i:
            check=plan['metrics'][k]
            assert np.allclose(check['mean'],v['mean'],rtol=0,atol=1e-10)
            assert v['up']==check['up'] and v['good']==check['x1']
        for title,lo,hi in bands:
            cut=np.s_[:,lo:hi];batch=gr[:,:,j][cut]
            b=dict(prob=x[cut].mean((0,1))*100/N,fixed=s['fixed'][cut].mean()*100/N,own=ok[cut].mean()*100,solo=u[cut].sum()/n,joint=joint[cut].mean()*100,h=ok[cut].sum(),b=u[cut].sum(),j=joint[cut].sum(),miss=(~fixed[cut]).sum(),grades=batch.sum((0,1)))
            b['added']=b['prob'][1]-b['fixed']
            if j<4:
                r=ref[k]['bins'][title]
                for m in ['h','b','j']:assert r[m]==b[m]
                assert np.array_equal(r['grades'],b['grades'])
            assert b['j']==n*(hi-lo)-b['miss']+b['b']
            v['bins'][title]=b
            rows.append([k,title,lo+1105,hi+1104,n,*b['prob'],b['fixed'],b['added'],b['h'],b['own'],b['miss'],b['b'],b['solo'],b['j'],b['joint'],*b['grades']])
        for r0 in [0,1,2,3]:
            for mark,wins in [('자체',win),('합산',comb)]:
                p=100*(wins[:,:,j].mean(0)-wins[:,:,r0].mean(0))
                q=ci(p,plan['counts']['all']*8)
                v['ci'][base[r0]+mark]=q;pairs.append([k,base[r0],mark,*q])
        for h,seed in enumerate(seq):
            ids=np.flatnonzero(u[h])+1105
            solo.append([k,seed,int(u[h,100:].sum()),int(u[h,50:].sum()),len(ids),ok[h].sum(),joint[h].sum(),' '.join(map(str,ids))])
            seedrows.append([k,seed,*x[h].mean(0)*100/N,*lift[h].mean(0)*100/N,up[h].sum(),ok[h].sum(),u[h].sum(),joint[h].sum()])
        for t in range(150):
            rounds.append([k,t+1105,*x[:,t].mean(0)*100/N,s['fixed'][:,t].mean()*100/N,ok[:,t].sum(),u[:,t].sum(),joint[:,t].sum(),*gr[:,t,j].sum(0)])
        periods=np.array([v['bins'][label]['prob'] for label in ['초기50','중간50','최근50']])
        v['trend']=bool((np.diff(periods,axis=0)>0).all())
        times.append([k,*v['mean'],*v['delta'],*v['delta10'],v['when'],v['upcum'],v['up'],149*n,v['good'],v['both'],v['improvedSeeds'],v['same'],*periods.T.ravel(),v['trend']])
        data[k]=v;raw=oldraw[tagof(k)]
        core.append([k,tagof(k),raw['mean'],raw['sd'],raw['sdDraw'],raw['theory'],*v['mean'],*v['delta'],v['when'],*[v['bins']['최근'+str(a)][field] for a in [50,100,150] for field in ['own','solo','joint']],*v['bins']['최근150']['grades']])
    table(pre+'확률변화',['방식 자체% 합산% X01대비자체%p X01대비합산%p X10대비자체%p X10대비합산%p 직전동반상승% 누적동반상승% 직전동반상승 전환수 X01동시유지 X01동시초과 평균동반개선시드 X01같은게임 초기자체% 중간자체% 최근자체% 초기합산% 중간합산% 최근합산% 연속상승'.split()]+times)
    table(pre+'핵심비교',['방식 원본 평균 표준편차 회차평균간표준편차 이론표준편차 자체확률% 합산확률% X01자체차%p X01합산차%p 동반상승% 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산% 5등 4등 3등 2등 1등'.split()]+core)
    table(pre+'구간별성적',['방식 기간 시작 종료 시드수 자체확률% 합산확률% 고정확률% 단독확률% 자체적중 자체% 고정미적중 단독적중 단독평균 합산적중 합산% 5등 4등 3등 2등 1등'.split()]+rows)
    table(pre+'단독회차',['방식 시드 최근50 최근100 최근150 자체적중 합산적중 단독회차목록'.split()]+solo)
    table(pre+'시드별',['방식 시드 자체확률% 합산확률% X01자체차%p X01합산차%p 동반상승 자체적중 단독적중 합산적중'.split()]+seedrows)
    table(pre+'회차별',['방식 회차 자체확률% 합산확률% 고정확률% 자체적중 단독적중 합산적중 5등 4등 3등 2등 1등'.split()]+rounds)
    table(pre+'적중률차이',['방식 기준 지표 차이%p 하한95 상한95 보정하한 보정상한'.split()]+pairs)
    save(out/(pre+'요약.json'),dict(time=time.time(),seeds=n,raw=oldraw,details=data,plan=sha(out/'후보확정.json')))
    print(i,n,len(keys),time.time(),flush=True)
def summary(i=0):return read(out/(['','추가'][i]+'요약.json'))
if __name__=='__main__':
    plan=wait_chosen()
    for i in range(2):score(plan,i)
