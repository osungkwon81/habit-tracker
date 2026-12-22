from zrules import *
focus={"f":(3,1,840),"g":(3,1,420),"h":(3,1,1680),"i":(3,2,840),"j":(3,3,840)}
def run(t):
 m,g,n=focus[t];code=100000*m+10000*g+n
 folder=Path('runs')/t;folder.mkdir()
 save(folder/'plan.json',dict(when=time.time(),label=t,kind=code,hashes={str(k):sha(k) for k in ['등록.json','zfocus.cpp','zfocus','focus.py','state/재현완료.json',td/'mix.hpp',prev/'tally',prev/'tally.cpp']}))
 def task(seed):
    file=folder/f'{seed}.bin';first=time.time()
    a=read(f'state/{seed}.replay.json')
    assert a['core']==sha(f'state/{seed}.replay.core')
    if m:assert read(hzdir/f'runs/B/{seed}.json')['data']==sha(hzdir/f'runs/B/{seed}.bin')
    raw=subprocess.check_output([str(root/'zfocus'),str(seed),str(root/file),str(code),'96'],cwd=prev)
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
    with ThreadPoolExecutor(max_workers=2) as w:list(w.map(task,seq))
    save(folder/f'part{i}.json',dict(time=time.time(),seeds=seq))
 print(t,'done',int(time.time()),flush=True)

if __name__=='__main__':
 save('보완계획.json',dict(when=time.time(),focus=focus,definition='Z 기본 후보에 H와 B 및 B 압축 전 후보를 더한 뒤 B 내부에서 다섯 쌍을 뽑고, 210장당 한 차례 번호를 교환하여 쌍이 포함된 새 선택지를 더함. 집중 수량 안에서 4번마다 교체에 유리한 구성을 시도.'))
 done=[]
 for t in focus:
    if time.time()>end-335:break
    run(t)
    for i in range(2):runone(t,i)
    done.append(t)
 save('보완완료.json',dict(when=time.time(),tags=done))
