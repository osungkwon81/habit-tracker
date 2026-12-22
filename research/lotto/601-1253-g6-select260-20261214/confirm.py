from extra import *
sys.path.insert(0,str(HERE))
from report import anchor
def compile_selected(keys):
    sources=json.loads((HERE/'selection-lock.json').read_text())
    assert digest(HERE/'select.cpp')==sources['sources']['select.cpp']
    assert digest(WORK/'frozen.hpp')==json.loads((HERE/'replay-build.json').read_text())['pre']
    cpp=(HERE/'select.cpp').read_text()
    assert cpp.count('for(int t=0;t<cases;t++){')==1
    selective=cpp.replace('for(int t=0;t<cases;t++){','for(int t:{'+','.join(map(str,keys))+'}){')
    proof=compile_cpp(selective,'selected')
    put('sensitivity-lock.json',dict(when=now(),ids=keys,build=proof,files={k:digest(HERE/k) for k in ['primary-lock.json','confirm.py','extra.py','새시드.md']}))
def prescore(tup):
    t,p,keys=tup
    path=work(t,p)
    tic=time.monotonic()
    complete=HERE/f'pool-{t}-{p}.npz'
    while not complete.exists() or not zipfile.is_zipfile(complete):
        if time.monotonic()-tic>1200:raise TimeoutError(str(complete))
        time.sleep(2)
    pool=np.load(complete);src=path.with_suffix('.bank')
    assert digest(src)==str(pool['deckhash'])
    dest=path.with_suffix('.limited')
    with dest.open('xb') as f:subprocess.run([WORK/'selected',WORK/'draws.tsv',src,str(p),'1001','1253'],stdout=f,check=True)
    x=np.fromfile(dest,schema).reshape(253,len(keys))
    if t in PRIMARY:
        prior=np.memmap(path.with_suffix('.idx'),schema,mode='r',shape=(253,504))
        assert np.array_equal(x,prior[:,keys]);print('equivalence',p,len(keys),now(),flush=True)
        return
    r=pool['rounds'];d=np.memmap(src,'<u8',mode='r',shape=(len(x),12000))
    assert np.all(np.diff(np.sort(x['ids']),axis=-1)>0)
    sub=x['ids'];ix=np.arange(253)[:,None,None]
    where=np.take_along_axis(sub,x['k'],axis=-1)
    g=d[ix,where]
    u=num(results(d[ix,sub],r))
    grades=results(g,r)
    assert np.all(num(grades)<=u) and np.all(u<=pool['raw'][:,None,:])
    assert np.all(np.diff(np.sort(g),axis=-1)>0)
    save(f'check-{p}',settings=keys,hash=digest(dest),games=g,counts=u,grades=grades,fair=x['fair'],rounds=r,raw=pool['raw'])
    print('extra seed',p,len(x),round(time.monotonic()-tic,1),now(),flush=True)
def launch():
    tick=time.monotonic()
    while not (HERE/'primary-lock.json').exists():
        if time.monotonic()-tick>1400:raise TimeoutError('no primary lock')
        time.sleep(3)
    keys=anchor()['check']
    compile_selected(keys)
    prescore(('x2',2,keys))
    with ThreadPoolExecutor(max_workers=2) as e:
        list(e.map(prescore,[(t,p,keys) for t,p in pairs(NEW)]))
def fresh():
    keys=anchor()['check'];assert all((HERE/f'check-{p}.npz').exists() for p in range(102,126))
    keep=[]
    for p in range(102,126):
        x=np.load(HERE/f'check-{p}.npz');assert np.array_equal(x['settings'],keys)
        assert np.array_equal(x['rounds'],np.arange(1001,1254))
        keep.append(x)
    g=np.concatenate([x['grades'] for x in keep],axis=0)
    stage=np.concatenate([x['counts'] for x in keep],axis=0)
    raw=np.concatenate([x['raw'] for x in keep],axis=0)
    fair=np.concatenate([x['fair'] for x in keep],axis=0)
    return keys,g,stage,raw,fair
def table():
    keys,g,stage,raw,fair=fresh()
    apps=[np.load(HERE/f'app-{t}.npz') for t in NEW]
    app=np.concatenate([x['grades'] for x in apps]);auto=np.concatenate([x['random'] for x in apps]);oldraw=np.concatenate([x['raw'] for x in apps])
    trials=len(g);assert trials==6072
    rowsOut=[['설정','묶음수','적중묶음','적중률%','5등','4등','3등','2등','1등','후보 적중 평균','후보 1등','원본 적중평균','원본 1등','이론 적중범위%']]
    for i,name in enumerate(['현행 균형형','앱 균등 자동',*[names[j] for j in keys]]):
        mat=app if i==0 else auto if i==1 else g[:,i-2]
        hit=(mat!=0).any(-1)
        extra=[stage[:,i-2].sum()/trials,stage[:,i-2,4].sum(),raw.sum()/trials,raw[:,4].sum(),fair[:,i-2].mean()*100/D] if i>1 else ['','',oldraw.sum()/trials if not i else '',oldraw[:,4].sum() if not i else '','']
        line=[name,len(hit),hit.sum(),hit.mean()*100,*num(mat).sum(0).tolist(),*extra]
        rowsOut.append(line)
        print(name,int(hit.sum()),round(hit.mean()*100,3),line[4:9],str(extra[1]),flush=True)
    rows('새24시드',rowsOut)
    first=[['시드','회차','남은 설정','최종 1등']]
    for i in np.flatnonzero(raw[:,4]):
        first.append([102+i//253,1001+i%253,' '.join(names[keys[j]] for j in np.flatnonzero(stage[i,:,4])),' '.join(names[keys[j]] for j in np.flatnonzero((g[i]==1).any(-1)))])
    rows('새시드원본1등',first)
    return keys,g,app,auto
if __name__=='__main__':
    if sys.argv[2]=='limited':launch()
    if sys.argv[2]=='summary':table()
