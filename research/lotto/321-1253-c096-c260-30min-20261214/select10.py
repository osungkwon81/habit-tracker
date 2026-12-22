from inputs import WORK,HERE,PREV,ORIG,freeze
from collect import results, WIN, DRAWS, seed_for,shortlist
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,sys,subprocess,time,gzip
OLD=[f'p{i}' for i in range(2,34,4)]
DATA=np.dtype([('seed','<u8'),('game','<u8',260),('reference','<u2',(2,10)),('baseCover','<i4'),('pad','<i4')])
OUT=np.dtype([('picks','<u2',10),('cover','<i4'),('sim','<u2',4)])
assert DATA.itemsize==2136 and OUT.itemsize==32
def jsonwrite(fn,obj):
    with (HERE/fn).open('x') as f:json.dump(obj,f,indent=2,ensure_ascii=False)
def refdir(tag):
    return PREV if tag in ['build','choose']+OLD else HERE
def prior(tag):
    dr=refdir(tag)
    pool=np.load(dr/f'{tag}-pool.npz')
    ref=np.load(dr/f'{tag}-all.npz')
    return pool,ref
def pack(tag):
    t=time.time()
    while not (refdir(tag)/f'{tag}-all.npz').exists():
        if time.time()-t>560:raise TimeoutError(tag)
        time.sleep(4)
    p,c=prior(tag)
    group=p['group']
    panels=p['panels'];rounds=p['rounds']
    n=len(rounds)
    assert np.array_equal(rounds,c['rounds']) and np.array_equal(panels,c['panels'])
    assert (np.bitwise_count(group)==6).all() and np.all(np.diff(np.sort(group,axis=1),axis=1)>0)
    d=np.zeros(n,DATA)
    d['seed']=p['seed'];d['game']=group
    d['reference']=c['idx'][:,[96,260]]
    d['baseCover']=c['fair'][:,4]
    assert np.array_equal([seed_for(int(a),int(b)) for a,b in zip(panels,rounds)],d['seed'])
    path=WORK/f'{tag}.dat'
    with path.open('xb') as f:d.tofile(f)
    return n
def run_part(tag,a,b):
    outfile=WORK/f'{tag}-{a}-{b}.binout'
    assert not outfile.exists()
    subprocess.run([WORK/'combine',WORK/f'{tag}.dat',outfile,str(a),str(b)],check=True)
    assert outfile.stat().st_size==129*32*(b-a)
    return outfile
def pilot():
    start=time.monotonic()
    pack('build')
    out=run_part('build',0,64)
    trial=np.fromfile(out,OUT).reshape(-1,129)
    print('First 64 batches',round(time.monotonic()-start,2),'seconds. Batches with an increase',int((trial['cover'][:,128]>trial['cover'][:,0]).sum()),'mean coverage',np.round(trial['cover'][:,[0,113,121,128]].mean(axis=0)/81450.6,4),flush=True)
if __name__=='__main__':pilot()
