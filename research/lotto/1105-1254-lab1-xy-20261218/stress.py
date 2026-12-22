from results import *
def stress(p):
    export=Path('proof')/'distribution'
    export.mkdir()
    samples=[1105,1155,1205,1254]
    support=np.arange(12001,dtype='i8')
    rows=[]
    for seed in [2101,3001]:
        file=export/f'{seed}.before'
        raw=subprocess.check_output(['./before',str(seed),str(file)])
        assert sha(file)==read(f'runs/ref/{seed}.json')['records']
        tr=np.frombuffer(raw,'<u8').reshape(150,3,12000)
        caps=np.fromfile(file,header).reshape(150,3)
        data=[]
        for j,code in enumerate(['W','X','Y0']):
            assert hashlib.sha256(tr[:,j].tobytes()).hexdigest()==read(f'runs/ref/{seed}.json')['pool'][j]
            data.append((code,caps[:,j],tr[:,j]))
        for code,exe,size,method in [('C','control',24,93),('N','compact',56,125)]:
            f=export/f'{seed}.{code}';metadata=read(f'runs/{code}/{seed}.json')
            cards0=subprocess.check_output(['./'+exe,str(seed),str(f),str(method),str(size)])
            assert sha(f)==metadata['records'] and hashlib.sha256(cards0).hexdigest()==metadata['pool'][0]
            data.append((code,np.fromfile(f,dataType(size))['basis'],np.frombuffer(cards0,'<u8').reshape(150,12000)))
        for tag,basis,g in data:
            ids=np.array(samples)-1105
            results=subprocess.check_output(['./distribution'],input=np.int32(len(ids)).tobytes()+g[ids].tobytes())
            a=np.frombuffer(results,'i4').reshape(len(ids),12001)
            assert (a.sum(1)==N).all() and (a@support==194130*12000).all()
            assert np.array_equal(a@(support**2),basis[ids]['second'])
            with (export/f'{seed}.{tag}.hist').open('xb') as out0:out0.write(results)
            for k,freq in zip(ids,a):
                ix=np.flatnonzero(freq)
                quant=np.searchsorted(np.cumsum(freq),np.array([.01,.05,.50,.95,.99])*N)
                rows.append([tag,seed,k+1105,freq@support/N,np.sqrt(freq@(support**2)/N-mu**2),ix.min(),*quant,ix.max(),freq[400:].sum()*100/N])
            print(seed,tag,int(time.time()),flush=True)
    table('조합전수분포',['원본 시드 회차 이론평균 이론표준편차 최소 1백분위 5백분위 중앙값 95백분위 99백분위 최대 400개이상%'.split()]+rows)
    save(export/'done.json',dict(samples=samples,seeds=[2101,3001],total=len(rows)*N,verified=len(rows),keys=base,evidence=sha(out/'조합전수분포.csv')))
if __name__=='__main__':stress(getplan())
