from metrics10 import *
from concurrent.futures import ThreadPoolExecutor
from collect import RECS
FMT=np.dtype([('idx','<i4',10),('covered','<i4')])
def part(job):
    tag,p=job
    file=WORK/f'{tag}-multi-{p}.out'
    assert not file.exists()
    data=WORK/f'{tag}-multi-{p}.in'
    end=PANELS[tag][-1]-PANELS[tag][1]+1
    panel=np.memmap(WORK/f'{tag}.in',dtype=RECS,mode='r',shape=(4,end))
    with data.open('xb') as f:panel[p].tofile(f)
    subprocess.run([WORK/'multi',data,WORK/f'{tag}-{p}.out',file],check=True)
    return np.fromfile(file,FMT).reshape(end,2)
def simulate(tag):
    wait_for(tag)
    t=time.time()
    d=load_chunk(tag)
    with ThreadPoolExecutor(max_workers=2) as e:
        result=np.concatenate(list(e.map(part,[(tag,p) for p in range(4)])))
    idx=result['idx']
    assert (idx>=0).all() and (idx<260).all() and (np.diff(np.sort(idx,axis=-1),axis=-1)>0).all()
    assert np.array_equal(idx[:,1,:5],d['idx'][:,0,:5])
    games=d['group'][np.arange(len(idx))[:,None,None],idx]
    fair=result['covered']
    assert (fair>=d['fair'][:,[4,3]]).all()
    grades=results(games,d['rounds'])
    with (HERE/f'{tag}-multi.npz').open('xb') as f:np.savez_compressed(f,idx=idx.astype('u2'),fair=fair,grades=grades)
    print('multi',tag,'seconds',round(time.time()-t,1),'coverage',np.round(fair.mean(axis=0)/81450.6,4),'eligible gains',(fair>d['fair'][:,[4,3]]).sum(axis=0),flush=True)
def aggregate(label,tags):
    d=read_many(tags)
    parts=[np.load(HERE/f'{t}-multi.npz') for t in tags]
    idx=np.concatenate([p['idx'] for p in parts])
    g=d['group'][np.arange(len(idx))[:,None,None],idx]
    grades=np.concatenate([p['grades'] for p in parts])
    fair=np.concatenate([p['fair'] for p in parts])
    assert np.array_equal(results(g,d['rounds']),grades)
    d['grades']=np.concatenate([d['grades'],grades],axis=1)
    summary={}
    for j in range(2):
        hits=(grades[:,j]>0).any(axis=1)
        eligible=(d['poolGrade']>0).any(axis=1)
        exact=fair[:,j]
        p=4-j
        x=g[:,j]
        first=(grades[:,j,:5]>0).any(axis=1)
        unique=np.bitwise_count(np.bitwise_or.reduce(x,axis=1))
        row=dict(n=len(hits),eligible=int(eligible.sum()),hits=int(hits.sum()),pct=100*hits.mean(),
                grade5to1=[int((grades[:,j]==k).sum()) for k in range(5,0,-1)],
                conditional=100*hits.sum()/eligible.sum(),meanUnique=unique.mean(),meanMatches=np.bitwise_count(x&WIN[d['rounds']-1,None]).mean(),
                first5=int(first.sum()),after5=int(hits.sum()-first.sum()),seedHits=hits.reshape(-1,253).sum(axis=1).tolist(),
                exactPct=pct(exact),fairVsBasePP=pct(exact-d['fair'][:,0]),fairVsOriginPP=pct(exact-d['fair'][:,p]),
                minDiff=int(np.min(exact-d['fair'][:,0])),improved=int((exact>d['fair'][:,0]).sum()),
                vs=vs(d,264+j))
        summary['S'+str(1+j)]=row
    writej(label+'-multi.json',summary)
    print(label,[(u['hits'],round(u['exactPct'],4),u['grade5to1']) for u in summary.values()],flush=True)
if __name__=='__main__':
    for token in sys.argv[2:]:
        if ':' in token:
            name,*tags=token.split(':')
            aggregate(name,tags)
        else:simulate(token)
