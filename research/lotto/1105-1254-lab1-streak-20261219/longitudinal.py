from observed import *
panels=[2001,2101]
labels=['기존','직전당첨후','직전미당첨후','상시변경','무관전환','이력갱신']
def make():
 folder=Path('rounds/long');folder.mkdir()
 files={str(cov/f'fixed/{j}.tsv'):sha(cov/f'fixed/{j}.tsv') for p in panels for j in range(p,p+16)}
 save('보조등록.json',dict(when=time.time(),early=[955,1104],late=[1105,1254],panels=panels,arm=labels,explanation='각각 16개 고정 시드. 두 구간은 따로 시작한다. 앱 기본 10게임을 유지하거나 공유 구조가 일정한 16세트 중 한 세트를 선발한다. 직전 당첨 뒤에만 바꿀 때와, 미당첨 뒤·상시·고정 난수·이력 갱신을 비교한다. 주 후보를 변경하지 않는다.',input=files,code={k:sha(k) for k in ['longitudinal.py','longcheck.cpp','longcheck','wheel.cpp','engine.hpp']}))
 def task(k):
    target=folder/f'{k}.bin'
    subprocess.run([str(root/'longcheck'),str(k),str(root/target)],cwd=cov,check=True)
    if k%5==1:print(k,time.time(),flush=True)
    return str(target),sha(target)
 with ThreadPoolExecutor(max_workers=2) as pool:proof=dict(pool.map(task,[j for p in panels for j in range(p,p+16)]))
 save('보조고정.json',dict(time=time.time(),proof=proof))
def history(start):
 truth=np.zeros((150,2),dtype='u8')
 raw=np.loadtxt(cov/'draws.tsv',dtype='i8')[start-1:start+149]
 for j,r in enumerate(raw):
    assert r[0]==start+j
    truth[j]=[sum(1<<(int(i)-1) for i in r[1:7]),1<<(int(r[7])-1)]
 return truth
def compare():
 rec=read('보조고정.json')
 for f0,h in rec['proof'].items():assert sha(f0)==h
 dt=np.dtype([('base','i4'),('basis',dataTypeFor(17)['basis']),('g',typ,17)])
 full={};rows=[]
 for p in panels:
    base=955 if p==2001 else 1105
    q=np.stack([np.fromfile(f'rounds/long/{j}.bin',dt) for j in range(p,p+16)])
    fixed=np.stack([np.loadtxt(cov/f'fixed/{j}.tsv',dtype='u8') for j in range(p,p+16)])
    assert q.shape==(16,150) and np.array_equal(q['g']['g'][:,:,0],fixed[:,:,23:33])
    s=fixed[:,:,2];anchor=fixed[:,:,3:23];truth=history(base)
    if p==2101:
       assert np.array_equal(truth,rowdata())
       ss,x=allrefs();assert np.array_equal(q['g'][:,:,0],x[:16,:,0])
    held=(np.bitwise_count(anchor&truth[None,:,0,None])>=3).any(-1)
    v=q['g']['v'];levels=grade(q['g']['g'],truth)
    g=((levels>0)*np.arange(1,6)).max(-1)
    choice=np.zeros((16,150,len(labels)),'i4');prior=np.zeros((16,len(labels)),'i4')
    rng=gates(s);historyScore=np.zeros((16,16))
    hits=np.zeros_like(choice)
    for t in range(150):
        z0=1+v[:,t,1:,1].argmax(-1)
        best=1+(historyScore+v[:,t,1:,1]/1000000.).argmax(-1)
        choice[:,t,1]=np.where(prior[:,1]>0,z0,0)
        choice[:,t,2]=np.where((prior[:,2]==0)&(t>0),z0,0)
        choice[:,t,3]=z0
        choice[:,t,4]=np.where(rng[:,t],z0,0)
        choice[:,t,5]=np.where(prior[:,5]>0,best,0)
        prior=hits[:,t]=g[np.arange(16)[:,None],t,choice[:,t]]
        historyScore=historyScore*.97+(g[:,t,1:]>=1)+3.*(g[:,t,1:]>=2)
    pos=np.arange(16)[:,None,None],np.arange(150)[None,:,None],choice
    stats=run_stats(hits,held,levels[pos],v[pos],choice)
    for j,k in enumerate(labels):
        vals={a:x[j] for a,x in stats.items()}
        full[str(base)+'_'+k]=vals
        rows.append([base,base+149,k,*vals['pr'],*[vals[a] for a in ['own','pairs','triple','high','better','joint','consecutive_rate']],*vals['grade']])
 table('보조300회정정','시작 끝 방식 자체확률 합산확률 자체실적 연속쌍 삼연속 4등이상 등수상승 합산실적 직후적중률 5등 4등 3등 2등 1등',rows)
 save(out/'보조300회정정.json',dict(when=time.time(),data=full))
 print('done',time.time(),flush=True)
if __name__=='__main__':compare()
