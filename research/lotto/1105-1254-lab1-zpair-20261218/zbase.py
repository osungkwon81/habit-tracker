from pathlib import Path
import sys,os,time,contextlib,subprocess,hashlib,csv,json
root=Path(__file__).resolve().parent
hzdir=root.parent/'1105-1254-lab1-hz-20261218'
sys.path.insert(0,str(hzdir))
with contextlib.chdir(hzdir):
 import hz_pick as hz
 from hz import f,read,save,sha,groups,np,N,typ,td,prev,old,grade,ci,bands,mu,dataType,ThreadPoolExecutor,orig,cov,rows,table
start=1797603433
end=start+1200
base=['기존','H-50-45-3-1800','B-51-30-1-120']
out=Path('결과')
def init():
 for d in [out,'state','logs','runs','sel']:Path(d).mkdir()
 assert read(hzdir/'종료기록.json')['archive']==sha(hzdir/'검증기록.json')
 files=['계획.md','zbase.py',hzdir/'종료기록.json',hzdir/'검증기록.json',hzdir/'결과/후보확정.json',cov/'draws.tsv',td/'sources.cpp',td/'mix.hpp',prev/'fill.hpp']
 save('등록.json',dict(start=start,end=end,when=time.time(),base=base,seeds=groups,draws=[1105,1254],files={str(k):sha(k) for k in files}))
 proof={}
 for i,seq in enumerate(groups):
  with contextlib.chdir(hzdir):
   p=hz.plan()
   s,x=hz.games(i,p,hz.base+base[1:])
   ss,r=hz.source(i)
  assert np.array_equal(ss,s)
  fn=Path(f'state/source{i}.npy')
  with fn.open('xb') as fp:np.save(fp,s,allow_pickle=False)
  proof[str(fn)]=sha(fn)
  for j,k in enumerate(seq):
   fn=Path(f'state/{k}.bin')
   with fn.open('xb') as fp:np.concatenate([r[j],x[j,:,3:]],axis=1).tofile(fp)
   proof[str(fn)]=sha(fn)
  print(s.dtype,x.shape,s.shape,flush=True)
 save('state/기준.json',dict(files=proof,when=time.time()))
def source(i):
 proof=read('state/기준.json')['files']
 fn=Path(f'state/source{i}.npy')
 assert proof[str(fn)]==sha(fn)
 for k in groups[i]:assert sha(f'state/{k}.bin')==proof[f'state/{k}.bin']
 return np.load(fn,allow_pickle=False),np.stack([np.fromfile(f'state/{k}.bin',typ).reshape(150,9) for k in groups[i]])
if __name__=='__main__':init()
