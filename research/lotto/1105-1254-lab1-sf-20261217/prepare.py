from pathlib import Path
import numpy as np,hashlib,time,subprocess,json,csv
from concurrent.futures import ThreadPoolExecutor
root=Path('결과')
prev=Path('../1105-1254-lab1-joint-20261217')
orig=Path('../1105-1254-lab1-hybrid-20261217')
cov=Path('../1105-1254-lab1-coverage-20261217')
groups=[list(range(2101,2172)),list(range(3001,3011))]
def sha(f):
    with open(f,'rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def read(f):return json.loads(Path(f).read_text())
def save(f,value):
    with open(f,'x') as fp:json.dump(value,fp,ensure_ascii=False,default=lambda x:x.tolist(),indent=1)
def write(tag,rows):
    with (root/(tag+'.csv')).open('x',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
def dtype(n,k):return np.dtype([('games','<u8',(n,10)),('wins','<i4',(n,2)),('meta','u1',k)])
inputtype=np.dtype([('seed','<u8'),('anchor','<u8',20),('games','<u8',(4,10)),('wins','<i4',(4,2))])
def get(p):return np.fromfile(f'runs/{p}.in',inputtype)
def record(seq,name):
    meta=read(prev/(name+'.json'))
    assert meta['seq']==seq and sha(prev/(name+'.npz'))==meta['sha']
    with np.load(prev/(name+'.npz')) as z:
        picks=z['pick'];areas=z['counts']
    files={};c=np.zeros(4,int)
    for ix,p in enumerate(seq):
        base=cov if p<3000 else cov/'extra'
        a,b,r,y=base/f'fixed/{p}.tsv',orig/f'runs/{p}.dat',orig/f'refined/{p}.dat',prev/f'runs/{p}.dat'
        for key,v in read(prev/f'runs/{p}.json')['hashes'].items():
            if key.endswith('.tmp'):continue
            z=prev/key;files[str(z)]=sha(z);assert files[str(z)]==v
        x=np.loadtxt(a,dtype='u8')
        e=np.fromfile(b,dtype(29,64));f=np.fromfile(r,dtype(10,32));m=np.fromfile(y,dtype(8,16))
        inp=np.zeros(150,inputtype)
        inp['seed']=x[:,2];inp['anchor']=x[:,3:23]
        ids=[meta['candidates'].index(k) for k in ['기존','R32','S1','F32']]
        pick=picks[ix][:,ids]
        for k in ['games','wins']:
            val=np.concatenate([e[k][:,[0,2]],f[k][:,[6,0,1,2,3,4,5]],m[k]],axis=1)
            inp[k]=val[np.arange(150)[:,None],pick]
        assert np.array_equal(inp['wins'],areas[ix][:,ids])
        assert (inp['wins'][:,2]>=inp['wins'][:,1]).all()
        assert np.all(x[:,0]==np.arange(1105,1255))
        diff=inp['wins'][:,3]-inp['wins'][:,1]
        c+=np.array([(pick[:,2]==13).sum(),(diff[:,0]>=0).sum(),(diff[:,1]>=0).sum(),(diff>=0).all(-1).sum()])
        with open(f'runs/{p}.in','xb') as fp:inp.tofile(fp)
        files[f'runs/{p}.in']=sha(f'runs/{p}.in')
    print(name,c)
    save(name+'_inputs.json',dict(hashes=files,matched=c))
if __name__=='__main__':
    record(groups[0],'main');record(groups[1],'extra')
