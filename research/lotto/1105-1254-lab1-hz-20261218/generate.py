from hz import *
def run(t,kind):
    folder=Path('runs')/t;folder.mkdir()
    save(folder/'plan.json',dict(when=time.time(),label=t,kind=kind,hashes={str(f):sha(f) for f in ['등록.json','mix.cpp','mix','generate.py',td/'mix.hpp',td/'frontier.hpp',prev/'tally',prev/'tally.cpp']}))
    def task(seed):
        file=folder/f'{seed}.bin';first=time.time()
        raw=subprocess.check_output([str(root/'mix'),str(seed),str(root/file),str(kind),'96'],cwd=prev)
        assert len(raw)==150*12000*8
        z=np.fromfile(file,dataType(96));assert len(z)==150 and z['options']['v'].min()>0
        assert (z['basis']['qty']==12000).all()
        score=subprocess.check_output([str(prev/'tally')],input=raw,cwd=prev)
        assert len(score)==3000
        with file.with_suffix('.raw').open('xb') as fp:fp.write(score)
        save(file.with_suffix('.json'),dict(data=sha(file),raw=hashlib.sha256(raw).hexdigest(),grade=sha(file.with_suffix('.raw')),seconds=time.time()-first))
        if seed%15==1 or seed in [2102,2171,3010]:print(t,seed,round(time.time()-first,2),int(time.time()),flush=True)
    for i,seq in enumerate(groups):
        with ThreadPoolExecutor(max_workers=4) as w:list(w.map(task,seq))
        save(folder/f'part{i}.json',dict(time=time.time(),seeds=seq))
def load(t,i):
    if t in 'GZH':
        with contextlib.chdir(td):return f.loadset(t,i)
    folder=Path('runs')/t
    assert read(folder/f'part{i}.json')['seeds']==groups[i]
    for name,h in read(folder/'plan.json')['hashes'].items():assert sha(name)==h
    data=[]
    for j in groups[i]:
        path=folder/f'{j}.bin';assert sha(path)==read(path.with_suffix('.json'))['data']
        data.append(np.fromfile(path,dataType(96)))
    return np.stack(data)
if __name__=='__main__':
    for j,t in enumerate('ABC'):run(t,170+j)
