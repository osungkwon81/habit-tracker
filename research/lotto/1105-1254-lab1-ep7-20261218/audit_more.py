from balance_ep import *
from concurrent.futures import ThreadPoolExecutor
import io,subprocess
def validate(part):
    pre='보조' if part=='main' else '보조추가'
    summary=read(result/(pre+'요약.json'))['data']
    keys,h,r,proof=load_more(part)
    s,v,g=arrays('W',part)
    draws=gettruth();n=len(s['seq']);counts=np.zeros((n,150,len(keys),5),'u1')
    def verify(i):
        seed=int(s['seq'][i])
        buf=io.BytesIO()
        start=time.time();index=[]
        for t in range(150):
            ids,inv=np.unique(h[i,t],return_inverse=True)
            assert np.array_equal(ids[:5],np.arange(5))
            rep,canonical,inverse=np.unique(np.sort(g[i,t,ids],axis=-1),axis=0,return_index=True,return_inverse=True)
            used=ids[canonical]
            assert np.array_equal(v[i,t,used[inverse]],v[i,t,ids])
            for b in [s['x'][i,t],draws[t],np.array([s['fixed'][i,t],len(used)],'i4')]:
                buf.write(b.tobytes())
            for m in used:
                buf.write(g[i,t,m].tobytes());buf.write(v[i,t,m].tobytes())
            index.append((len(used),inverse[inv]))
        test=subprocess.check_output(['./audit-all'],input=buf.getvalue())
        arr=np.frombuffer(test,'u1').reshape(-1,5);pos=0
        for t,(k,inv) in enumerate(index):
            counts[i,t]=arr[pos:pos+k][inv];pos+=k
        assert len(arr)==pos
        save(result/'보조설정별검산'/f'{seed}.json',dict(seed=seed,distinct=pos,minDistinct=min(k for k,_ in index),digest=hashlib.sha256(test).hexdigest()))
        print(seed,pos,round(time.time()-start,3),int(time.time()),flush=True)
        return pos
    with ThreadPoolExecutor(max_workers=2) as pool:
        c=list(pool.map(verify,range(n)))
    dx=np.bitwise_count(s['x']&draws[None,:,0,None]).max(-1)<3
    win=counts.sum(-1,dtype='u1')>0
    for length in [50,100,150]:
        gr=counts[:,-length:].sum((0,1))
        a=win[:,-length:].sum((0,1))
        l=(win[:,-length:]&dx[:,-length:,None]).sum((0,1))
        j=l+(~dx[:,-length:]).sum()
        for i,k in enumerate(keys):
            b=summary[k]['bins']['최근'+str(length)]
            assert np.array_equal(gr[i],b['grades'])
            assert [a[i],l[i],j[i]]==[b['h'],b['b'],b['j']]
    save(result/(pre+'전체선발검산.json'),dict(count=sum(c),sets=len(keys),input=proof,n=n,p=part,source=sha('allcheck.cpp'),program=sha('audit-all'),startSeeds=s['seq'],time=time.time()))
if __name__=='__main__':
    (result/'보조설정별검산').mkdir()
    for part in ['main','extra']:
        tag='보조' if part=='main' else '보조추가'
        while not (result/(tag+'회차별.csv')).exists():
            if time.time()>1797593200:raise TimeoutError()
            time.sleep(4)
        validate(part)
