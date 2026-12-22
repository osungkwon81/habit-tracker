from zbase import *
arms={'Z':(0,0,840),'O':(0,0,0),'U':(0,1,840),'T':(0,2,840),'C':(0,3,840),'L':(0,4,840),
      'A':(0,0,420),'D':(0,1,420),'E':(0,2,420),'F':(0,3,420),'G':(0,4,420),
      'I':(0,0,1680),'J':(0,1,1680),'K':(0,2,1680),'M':(0,3,1680),'N':(0,4,1680),
      'P':(1,0,0),'Q':(1,0,840),'R':(1,1,840),'S':(1,4,840),
      'V':(2,1,840),'W':(2,4,840),'X':(2,5,840),'Y':(2,1,420),'a':(2,4,420),'b':(2,5,420),
      'c':(2,1,1680),'d':(2,4,1680),'e':(2,5,1680)}
def run(t):
 m,g,n=arms[t];code=100000*m+10000*g+n
 folder=Path('runs')/t;folder.mkdir()
 save(folder/'plan.json',dict(when=time.time(),label=t,kind=code,hashes={str(k):sha(k) for k in ['등록.json','zpool.cpp','zpool2','zgen.py','state/재현완료.json',td/'mix.hpp',prev/'tally',prev/'tally.cpp']}))
 def task(seed):
    file=folder/f'{seed}.bin';first=time.time()
    a=read(f'state/{seed}.replay.json')
    assert a['core']==sha(f'state/{seed}.replay.core')
    if m:assert read(hzdir/f'runs/B/{seed}.json')['data']==sha(hzdir/f'runs/B/{seed}.bin')
    raw=subprocess.check_output([str(root/'zpool2'),str(seed),str(root/file),str(code),'96'],cwd=prev)
    assert len(raw)==150*12000*8
    z=np.fromfile(file,dataType(96));assert len(z)==150 and z['options']['v'].min()>0
    assert (z['basis']['qty']==12000).all()
    pool=hashlib.sha256(raw).hexdigest()
    if t=='Z':assert pool==a['original']['pool'] and sha(file)==a['original']['records']
    score=subprocess.check_output([str(prev/'tally')],input=raw,cwd=prev)
    assert len(score)==3000
    with file.with_suffix('.raw').open('xb') as fp:fp.write(score)
    if t=='Z':assert sha(file.with_suffix('.raw'))==a['original']['raw']
    save(file.with_suffix('.json'),dict(data=sha(file),raw=pool,grade=sha(file.with_suffix('.raw')),pairs=sha(str(file)+'.pairs'),seconds=time.time()-first))
    if seed==2101:print(t,round(time.time()-first,3),int(time.time()),flush=True)
 for i,seq in enumerate(groups):
    with ThreadPoolExecutor(max_workers=5) as w:list(w.map(task,seq))
    save(folder/f'part{i}.json',dict(time=time.time(),seeds=seq))
 print(t,'done',int(time.time()),flush=True)
def load(t,i):
 folder=Path('runs')/t
 assert read(folder/f'part{i}.json')['seeds']==groups[i]
 for name,h in read(folder/'plan.json')['hashes'].items():assert sha(name)==h
 data=[]
 for j in groups[i]:
    path=folder/f'{j}.bin';assert sha(path)==read(path.with_suffix('.json'))['data']
    data.append(np.fromfile(path,dataType(96)))
 return np.stack(data)
if __name__=='__main__':
 save('원본계획.json',dict(when=time.time(),arms=arms))
 for tag in arms:
    if time.time()>end-300:break
    run(tag)
 save('원본완료.json',dict(when=time.time(),tags=[t for t in arms if Path(f'runs/{t}/part1.json').exists()]))
