from select_cases import *
codes=base
result=dst
def compiled(tags,part):
    names=base.copy();stats={};proof={};n=71 if part=='main' else 10
    parts=[np.broadcast_to(np.arange(5,dtype='<u2'),(n,150,5))]
    for tag in tags:
        fn=files(tag,part)+'.checked.json'
        z=read(fn);proof[fn]=sha(fn)
        for f,w in z['hashes'].items():assert sha(f)==w
        assert list(z['data'])==defs(tag)[0]
        names+=list(z['data']);stats.update(z['data'])
        parts.append(np.fromfile(files(tag,part)+'.pick','<u2').reshape(n,150,-1))
    return names,np.concatenate(parts,axis=-1),stats,proof
def arrays(tag,part):
    seq,x,fixed,v,g=pack(tag,part)
    return dict(seq=np.array(seq),x=x,fixed=fixed),v,g
def gettruth():
    with contextlib.chdir(old):
        from evaluate import gettruth as original
        return original()
def decide():
    tags='OXW'
    for t in tags:
        while not Path(files(t,'extra')+'.checked.json').exists():
            if time.time()>1797593180:raise TimeoutError(t)
            time.sleep(4)
    names,h,rows,proof=compiled(tags,'main')
    v=archived('main')[3]
    target=int((np.diff(v[:,:,3],axis=1)>0).all(-1).sum())
    assert target==5347
    def rank(k):
        r=rows[k];a=r['up'];b=r['held'];ok=a>=target
        return (r['trend'],ok,b if ok else a,a if ok else b,r['joint'],r['own'])
    valid=[k for k in rows if rows[k]['eligible']]
    pick=dict(main=max(valid,key=rank))
    for stat in ['up','held','joint','own','big']:
        pick[stat]=max(valid,key=lambda k:(rows[k][stat],rank(k)))
    pick['relaxed']=max((k for k in rows if not rows[k]['eligible']),key=rank)
    pick['both']=max((k for k in valid if k[2]=='B'),key=rank)
    pick['frontier']=max((k for k in valid if k[2]=='P'),key=rank)
    for t in tags:pick[t]=max((k for k in valid if k.startswith(t+'-')),key=rank)
    counts=dict(total=len(rows),qualified=len(valid),trend=sum(r['trend'] for r in rows.values()),trendEligible=sum(rows[k]['trend'] for k in valid),atTarget=sum(rows[k]['up']>=target for k in valid))
    save('결과/선발확정.json',dict(tags=tags,time=time.time(),chosen=pick,counts=counts,source=proof,ref=target,files={n:sha(n) for n in ['실험계획.md','선발규칙.md','policy.cpp','decision.py','등록.json']}))
    print(counts,pick,rows[pick['main']],time.time(),flush=True)
if __name__=='__main__':decide()
