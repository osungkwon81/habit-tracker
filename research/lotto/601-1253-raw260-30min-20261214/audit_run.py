from runext import *
def check_set(m,gg,rounds):
    assert (np.diff(np.sort(m,axis=-1),axis=-1)>0).all()
    assert (np.bitwise_count(m)==6).all() and (m<(1<<45)).all()
    nums=DRAWS[rounds-1,1:].astype('u8')
    hits=np.zeros_like(m,'u1')
    pattern=(len(m),)+(1,)*(m.ndim-1)
    for j in range(6):
        hits+=((m>>(nums[:,j]-1).reshape(pattern))&1).astype('u1')
    bonus=((m>>(nums[:,6]-1).reshape(pattern))&1)>0
    value=np.select([hits==6,(hits==5)&bonus,hits==5,hits==4,hits==3],[1,2,3,4,5],0)
    assert np.array_equal(value,gg)
    return hits.size
def brute(m,expected):
    tips=''.join('1001 '+' '.join(map(str,g))+'\n' for g in m)
    z=subprocess.run([WORK/'cover'],input=tips,text=True,capture_output=True,check=True)
    assert np.array_equal(np.array(z.stdout.split(),dtype=int),expected)
def inspect(p):
    tag=f'panel{p}';summary={'seed':p,'games':0,'full':0}
    with np.load(HERE/(tag+'-fair.npz')) as c:
        for source in [f'ref{p}',tag,tag+'-deep',f'control{p}']:
            with np.load(HERE/(source+'.npz')) as v:
                g=v['games'].reshape(1012,-1,10);r=v['rounds']
                fair=(c if source==tag else v)['fair'].reshape(1012,-1)
                summary['games']+=check_set(g,v['grades'].reshape(g.shape),r)
                n=g.shape[1]
                idx=np.arange(0,n,16) if source==tag else np.arange(n)
                pick=(np.arange(len(idx))*47+11)%1012
                brute(g[pick,idx],fair[pick,idx])
                summary['full']+=len(idx)
    summary['sha']={f.name:checked(f.read_bytes()) for f in [HERE/(x+'.npz') for x in [f'ref{p}',tag,tag+'-deep',tag+'-fair',f'control{p}']]}
    return summary
if __name__=='__main__':
    path=HERE.parent/'1001-1253-current-ten-20261207/coverage.cpp'
    subprocess.run(['clang++','-mcpu=native','-std=c++17','-O3',path,'-o',WORK/'cover'],check=True)
    audit=[]
    for p in P:
        t=time.monotonic()
        while not all((HERE/x).exists() for x in [f'control{p}.npz',f'panel{p}-fair.npz']):
            if time.monotonic()-t>650:raise TimeoutError(p)
            time.sleep(3)
        value=inspect(p);audit.append(value)
        print('checked',p,value['games'],value['full'],time.strftime('%H:%M:%S'),flush=True)
    with (HERE/'audit.json').open('x') as f:json.dump(audit,f,indent=1)
