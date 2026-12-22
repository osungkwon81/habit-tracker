from score import *
import refs,freeze
NEW=[f'n{p}' for p in range(102,126,4)]
for t in NEW:EXT[t]=(int(t[1:]),1001,1253,None)
def appseg(p):
    first=1001
    while first<=1253 and (WORK/f'{p}-{first}.bin').exists():
        assert (WORK/f'{p}-{first}.bin').stat().st_size==refs.POOL.itemsize
        first+=1
    if first<=1253:freeze.generate((p,first,1253))
def freshapp():
    with zipfile.ZipFile(verified('source.zip')) as z:
        meta=json.loads(z.read('inputs.json'))
        for name in ['balanced.jar','support.jar']:
            if not (WORK/name).exists():
                with (WORK/name).open('xb') as f:f.write(z.read(name))
            assert digest(WORK/name)==meta[name]
        for file in [freeze.jsonjar,freeze.stdlib]:assert digest(file)==meta[file.name]
    refs.HERE=HERE
    with ThreadPoolExecutor(max_workers=4) as e:
        todo={p:e.submit(appseg,p) for p in range(102,126)}
        for t in NEW:combine(t,todo)
def combine(t,todo):
        a=EXT[t][0]
        tick=time.monotonic()
        for p in range(a,a+4):
            todo[p].result()
        verifiedset=refs.verify(a,t,1001,1253)
        raw=[];games=[];automatic=[]
        for p,r,s,h,f in verifiedset:
            q=np.fromfile(WORK/f'{p}-{r}.bin',refs.POOL)[0]
            raw.append(q['features']['mask'].copy())
            games.append(q['app'][:10].copy())
            automatic.append(q['auto'].copy())
        r=np.tile(np.arange(1001,1254),4)
        g=np.stack(games);u=np.stack(automatic);d=np.stack(raw)
        assert g.shape==u.shape==(1012,10)
        assert np.all(np.diff(np.sort(g),axis=-1)>0) and np.all(np.diff(np.sort(u),axis=-1)>0)
        save('app-'+t,rounds=r,games=g,grades=results(g,r),auto=u,random=results(u,r),raw=num(results(d,r)))
        print('new reference',t,round(time.monotonic()-tick,2),now(),flush=True)
if __name__=='__main__':
    if sys.argv[2]=='app':freshapp()
    if sys.argv[2]=='raw':
        assert json.loads((HERE/'replay-build.json').read_text())['compiled'][1]==digest(WORK/'regen')
        with ThreadPoolExecutor(max_workers=int(sys.argv[3])) as e:proof=list(e.map(regenerate,pairs(NEW)))
        put('extra-pools.json',proof)
