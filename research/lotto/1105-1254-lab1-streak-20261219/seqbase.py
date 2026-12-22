from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,contextlib,time,json,hashlib,subprocess,csv,struct,math
root=Path(__file__).resolve().parent
prior=root.parent/'1105-1254-lab1-zpair-20261218'
sys.path.insert(0,str(prior))
with contextlib.chdir(prior):
 import zpick as pre
 from zpick import np,read,save,sha,grade,N,groups,old,typ,prev,td,hzdir
orig=(prior/pre.orig).resolve()
cov=(prior/pre.cov).resolve()
out=Path('결과')
start=1797605200
end=start+3600
z='Z-S4-30-180-5'
prior_names=pre.base+['V-51-30-1-120',z]
names=prior_names+['Z-균등','독립균등']
ns=sum(map(len,groups))
seeds=[n for g in groups for n in g]
def rowdata():
 with contextlib.chdir(prior):return old.truth()
def table(title,header,body):
 if type(header)==str:header=header.split()
 with (out/(title+'.csv')).open('x',encoding='utf-8-sig',newline='') as fp:
    w=csv.writer(fp);w.writerow(header)
    for row in body:
        assert len(row)==len(header)
        w.writerow(row)
def wait(path,cut=0):
 while not Path(path).is_file():
    if time.time()>end-cut:raise TimeoutError(path)
    time.sleep(2)
 return read(path)
def loadstate():
 files=read('고정.json')['files']
 for k,v in files.items():assert sha(k)==v
 a=np.load('state/fixed.npy',allow_pickle=False)
 b=np.stack([np.fromfile(f'state/{seed}.ref',typ).reshape(150,len(prior_names)) for seed in seeds])
 return a,b
def init():
 for k in ['state','logs','work','rounds','cases','audit','결과']:Path(k).mkdir()
 assert read(prior/'종료기록.json')['archive']==sha(prior/'검증기록.json')
 assert rowdata().shape==(150,2)
 inputs=['설계.md','seqbase.py',prior/'종료기록.json',prior/'검증기록.json',prior/'결과/후보확정.json',prior/'결과/요약.json',prior/'결과/추가요약.json',cov/'draws.tsv',prior/'zpool.cpp',prev/'tally',orig/'audit']
 save('등록.json',dict(time=time.time(),start=start,end=end,draws=[1105,1254],train=[1105,1204],later=[1205,1254],seeds=groups,control=names,hashes={str(k):sha(k) for k in inputs}))
 files={};fixed=[]
 for i,seq in enumerate(groups):
    with contextlib.chdir(prior):
        p=pre.plan();s,b=pre.games(i,p,prior_names)
        assert np.all(s['r']==np.arange(1105,1255))
    fixed.append(s)
    for j,k in enumerate(seq):
        path=Path(f'state/{k}.ref')
        with path.open('xb') as fp:b[j].tofile(fp)
        files[str(path)]=sha(path)
        info=read(prior/f'state/{k}.replay.json')
        assert sha(prior/f'state/{k}.replay.core')==info['core']
        assert read(prior/f'runs/Z/{k}.json')['raw']==info['original']['pool']
 path=Path('state/fixed.npy')
 with path.open('xb') as f:np.save(f,np.concatenate(fixed))
 files[str(path)]=sha(path)
 save('고정.json',dict(time=time.time(),files=files,keys=prior_names))
 print(len(seeds),np.concatenate(fixed).shape,prior_names,int(time.time()),flush=True)
if __name__=='__main__':init()
