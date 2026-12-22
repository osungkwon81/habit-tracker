from join_ep import *
import subprocess
from concurrent.futures import ThreadPoolExecutor
from paired_ep import pairkeys
keys1=['E-P7-21']+[q['main'] for q in choices()]
def run():
    folder=result/'공통추첨'
    folder.mkdir()
    keys=keys1;h=extract3('main',keys)
    s,v,g=arrays('W','main');n=len(g);assert n==71
    plan=np.sort(g[np.arange(n)[:,None,None],np.arange(150)[None,:,None],h[:,:,[keys.index(k) for k in keys1]]],axis=-1)
    raw=np.concatenate((s['x'],plan.reshape(71,150,40)),axis=-1)
    expected=v[np.arange(n)[:,None,None],np.arange(150)[None,:,None],h[:,:,[keys.index(k) for k in keys1]],1].sum(0)
    idx=np.arange(-71,72)
    def count(t):
        src=np.int32(n).tobytes()+raw[:,t].tobytes()
        t0=time.time()
        y=subprocess.check_output([str(old/'paired-draws')],input=src)
        hist=np.frombuffer(y,dtype='i4').reshape(3,143)
        assert (hist.sum(1)==N).all()
        assert np.array_equal(hist@idx,expected[t,1:]-expected[t,0])
        with (folder/f'{1105+t}.bin').open('xb') as fp:fp.write(y)
        print(t+1105,round(time.time()-t0,3),int(time.time()),flush=True)
        return hist
    with ThreadPoolExecutor(max_workers=2) as pool:
        result0=np.stack(list(pool.map(count,range(150))))
    out={}
    for j,k in enumerate(keys1[1:]):
        dist=np.array([1.])
        for t in range(150):dist=np.convolve(dist,result0[t,j]/N)
        assert abs(dist.sum()-1)<1e-10
        half=len(dist)//2
        z=np.arange(-half,half+1)
        out[k]=dict(better=dist[half+1:].sum(),equal=dist[half],worse=dist[:half].sum(),
            expect=(dist@z)/(71*150)*100,interval=(np.searchsorted(dist.cumsum(),[.025,.975])-half)/(71*150)*100)
    print(out,flush=True)
    save(folder/'조합별.json',dict(methods=keys1,main=out,source=sha(old/'paired_draws.cpp'),program=sha(old/'paired-draws'),time=time.time()))
def single():
    for prefix0,part,seq in [('', 'main', groups[0]),('추가','extra',groups[1])]:
        paired=np.stack([np.fromfile(result/f'교체검사/{p}.dat','i4').reshape(150,len(pairkeys),4) for p in seq])
        rows=[];dist=np.ones((len(seq),len(pairkeys),1))
        for t in range(150):
            plus=paired[:,t,:,2:3]/N;loss=paired[:,t,:,3:4]/N
            add=np.zeros((*dist.shape[:2],dist.shape[2]+2))
            add[:,:,2:]+=dist*plus;add[:,:,1:-1]+=dist*(1-plus-loss);add[:,:,:-2]+=dist*loss
            dist=add
        assert np.allclose(dist.sum(-1),1,rtol=0,atol=1e-10)
        same=np.prod(1-paired[:,:,:,2:].sum(3)/N,axis=1).mean(0)*100
        for j,k in enumerate(pairkeys):
            d=dist[:,j].mean(0)*100
            rows.append([k,d[151:].sum(),d[150],d[:150].sum(),same[j],np.dot(np.arange(-150,151),d)/100])
        write(prefix0+'동일묶음재추첨',[['방식','합산당첨회차증가%','합산당첨회차동률%','합산당첨회차감소%','모든회차동일결과%','150회기대차이']]+rows)
if __name__=='__main__':single();run()
