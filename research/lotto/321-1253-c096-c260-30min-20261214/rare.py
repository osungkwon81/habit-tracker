from stats10 import *
RDATA=np.dtype([('rows',OUT,2),('nodes','<i4'),('leaves','<i4')])
def chunk(job):
    tag,a,b=job
    path=WORK/f'{tag}-rare-{a}.out'
    assert not path.exists()
    subprocess.run([WORK/'rare',WORK/f'{tag}.dat',WORK/f'{tag}-before',path,str(a),str(b)],check=True)
    val=np.fromfile(path,dtype=RDATA)
    assert len(val)==b-a
    return val
def run_rare(tag):
    d,x,p,c,base=fetch(tag)
    t=time.time()
    n=len(d['grades'])
    first=np.empty((n,2),OUT)
    for k in ['cover','sim','picks']:first[k]=x[k][:,[2,4]]
    with (WORK/f'{tag}-before').open('xb') as f:first.tofile(f)
    with ThreadPoolExecutor(max_workers=2) as ex:
        data=np.concatenate(list(ex.map(chunk,[(tag,a,min(a+100,n)) for a in range(0,n,100)])))
    rec=data['rows']
    idx=rec['picks'];fair=rec['cover']
    assert np.all(idx<260) and np.all(np.diff(np.sort(idx,axis=-1),axis=-1)>0)
    games=p['group'][np.arange(n)[:,None,None],idx]
    assert np.all(fair[:,0]>=x['cover'][:,2]) and np.all(fair[:,1]>=c['fair'][:,4])
    raw=WORK/f'{tag}.rinput'
    with raw.open('xb') as f:games.tofile(f)
    subprocess.run([WORK/'count',raw,WORK/f'{tag}.rout','113','1'],check=True)
    independent=np.fromfile(WORK/f'{tag}.rout','<i4').reshape(n,2)
    assert np.array_equal(fair,independent)
    grades=results(games,p['rounds'])
    assert np.array_equal(grades,c['poolGrade'][np.arange(n)[:,None,None],idx])
    size=np.bitwise_count(np.bitwise_or.reduce(games,axis=-1))
    with (HERE/f'{tag}-rare.npz').open('xb') as f:np.savez_compressed(f,picks=idx,cover=fair,grades=grades,
        sim=rec['sim'],size=size,nodes=data['nodes'],leaves=data['leaves'])
    print(tag,round(time.time()-t,1),'s, nodes',round(data['nodes'].mean()),'improved',int((fair[:,0]>first['cover'][:,0]).sum()),'Y1 mean',round(fair[:,0].mean()/81450.6,5),flush=True)
if __name__=='__main__':
    for attr in sys.argv[2:]:
        if attr=='old':
            for t in OLD:run_rare(t)
        else:run_rare(attr)
