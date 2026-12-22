from seqbase import *
def one(k):
 dest=Path('work/ref')
 raw=subprocess.check_output([str(root/'baseline'),str(k),str(root/dest)],cwd=prev)
 assert len(raw)==150*12000*8
 data=read(prior/f'runs/Z/{k}.json')
 assert hashlib.sha256(raw).hexdigest()==data['raw']
 fn=dest/f'{k}.bin';assert np.fromfile(fn,typ).shape==(300,)
 score=subprocess.check_output([str(prev/'tally')],input=raw,cwd=prev)
 assert hashlib.sha256(score).hexdigest()==data['grade']
 if k%10==1:print(k,int(time.time()),flush=True)
 return str(fn),sha(fn)
def allrefs():
 s,b=loadstate()
 proof=read('대조군.json')
 for k,v in proof['files'].items():assert sha(k)==v
 d=np.stack([np.fromfile(f'work/ref/{k}.bin',typ).reshape(150,2) for k in seeds])
 return s,np.concatenate([b,d],axis=2)
if __name__=='__main__':
 assert not list(Path('work/ref').iterdir())
 save('대조경로정정.json',dict(time=time.time(),salts=['0xe2adb9cf3217db49','0xa76de3184c429156'],check={k:sha(k) for k in ['controls.py','baseline.cpp','baseline','등록.json','고정.json']}))
 with ThreadPoolExecutor(max_workers=4) as pool:records=dict(pool.map(one,seeds))
 save('대조군.json',dict(time=time.time(),files=records))
