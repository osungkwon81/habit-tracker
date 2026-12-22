from zbase import *
def task(seed):
 f=Path('state')/f'{seed}.replay'
 now=time.time()
 raw=subprocess.check_output([str(root/'clone'),str(seed),str(root/f),'153','96'],cwd=prev)
 ref=read(td/f'runs/Z/{seed}.json')
 assert len(raw)==150*12000*8 and hashlib.sha256(raw).hexdigest()==ref['pool']
 assert sha(f)==ref['records']==sha(td/f'runs/Z/{seed}.bin')
 save(str(f)+'.json',dict(time=time.time(),original=ref,core=sha(str(f)+'.core')))
 if seed%10==1 or seed==2102:print(seed,round(time.time()-now,2),int(time.time()),flush=True)
if __name__=='__main__':
 save('state/재현계획.json',dict(files={k:sha(k) for k in ['clone.cpp','clone','replay.py','등록.json']},when=time.time()))
 with ThreadPoolExecutor(max_workers=5) as w:list(w.map(task,sum([list(q) for q in groups],[])))
 save('state/재현완료.json',dict(when=time.time(),count=sum(map(len,groups))))
