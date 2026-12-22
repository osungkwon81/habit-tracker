from selection_pool import *
def collect(part):
    data={}
    for t in order:
        fn=prefix(t,part)
        r=read(fn+'.json')
        data.update(r['rows'])
    return data
def select():
    while not (plans/'complete.json').is_file():
        if time.time()>1797595980:raise TimeoutError('selection')
        time.sleep(4)
    rows=collect('main')
    assert len(rows)==read(plans/'complete.json')['count']
    n=71*150
    calc=original('main')['refs']['v']
    refmeans=calc.mean((0,1))
    dif=refmeans[2]-refmeans[3]
    def good(k):
        d=rows[k]['delta']
        return all(x>0 and x>y for x,y in zip(d,dif))
    def primary(k):
        r=rows[k];a,b=r['delta']
        return (good(k),min(a,b),b,a,r['up'])
    def trend(k):return (rows[k]['up'],rows[k]['held'],*primary(k))
    def carry(k):return (rows[k]['held'],rows[k]['up'],*primary(k))
    def own(k):return (rows[k]['delta'][0],rows[k]['delta'][1])
    def union(k):return own(k)[::-1]
    safe=[k for k in rows if k[2] in 'SB'];valid=[k for k in safe if good(k)]
    assert all(rows[k]['safe']==n for k in safe)
    strict=max(safe,key=primary)
    assert all(primary(strict)>=primary(k) for k in rows if rows[k]['safe']==n)
    names=dict(main=strict,own_guarded=max((k for k in rows if k[2] in 'SBJ'),key=own),
        joint=max(safe,key=union),up=max(valid,key=trend),held=max(valid,key=carry),
        high=max(rows,key=own),unrestricted=max(rows,key=union),direct=max([k for k in rows if k[2]=='D'],key=primary),
        single=max((k for k in safe if k[0]!='X'),key=primary),
        fresh=max((k for k in safe if k[0] in 'FAKGC'),key=primary))
    names['common']=max((k for k in rows if k[2]=='D' and int(k[3:])>read(f'runs/{k[0]}/plan.json')['width']-10),key=primary)
    per={}
    for t in order:
        pool=[k for k in rows if k[0]==t]
        strict0=[k for k in pool if k[2] in 'SB']
        com=[k for k in pool if k[2]=='D'][-10:]
        per[t]=dict(main=max(strict0 or pool,key=primary),common=max(com,key=primary),common_equal=com[3],highest=max(pool,key=own),own_guarded=max([k for k in pool if k[2] in 'SBJ'] or pool,key=own))
    counts=dict(total=len(rows),safe=len(safe),improved=len(valid),trend=sum(r['trend'] for r in rows.values()),safeTrend=sum(rows[k]['trend'] for k in valid))
    files=['실험계획.md','원본과선발.md','등록.json','selection_pool.py','rank_pool.py','policy.cpp','runs/recipe.tsv','결과/선발표.csv']
    proof={p:sha(p) for p in files+[prefix(t,'main')+'.json' for t in order]}
    save(result/'선발확정.json',dict(time=time.time(),selected=names,byBank=per,counts=counts,ref=ref,means=refmeans,digest=proof))
    print(counts,names,rows[strict],time.time(),flush=True)
def frozen():
    p=read(result/'선발확정.json')
    for f,h in p['digest'].items():assert sha(f)==h
    return p
def combined(part):
    src,info=slots('X',part)
    n=len(src);offset=4;lut={};mapping=[]
    for t in order:
        length=read('runs/'+t+'/plan.json')['width']
        lut[t]=offset;mapping+=[t]*length
        offset+=length
    assert info.shape==(n,150,offset)
    return src,info,lut,np.array(['기준']*4+mapping)
def get_h(tag,part,lut):
    file,h=get(tag,part)
    n=len(h);w=file['width'];off=lut[tag]
    if tag!='X':h=np.where(h>=4,h+(off-4),h).astype('<u2')
    p=np.concatenate([np.broadcast_to(np.arange(off,off+w,dtype='<u2'),(n,150,w)),h],axis=-1)
    labels=list(file['rows']);assert len(labels)==p.shape[-1]
    return labels,p,file['rows']
def selected_h(part,lut,labels):
    n=len(groups[int(part=='extra')])
    slots0=np.zeros((n,150,len(labels)),dtype='u2')
    for j,k in enumerate(labels):
        if k in ref:slots0[:,:,j]=ref.index(k)
    for t in order:
        want=[k for k in labels if k not in ref and k[0]==t]
        if not want:continue
        ids,h,_=get_h(t,part,lut)
        for k in want:slots0[:,:,labels.index(k)]=h[:,:,ids.index(k)]
    assert (slots0[:,:,len(ref):]>0).all()
    return slots0
if __name__=='__main__':select()
