from spread import *
def run(work):
    lock('r8-lock.json',{},['R8.tsv','r8.cpp','r8.py','select.cpp','상위보조.md',work/'r8',work/'select.hpp'])
    dtype=np.dtype([('m','<u8',(12000,)),('ix','<u2',(68,10))])
    selected=[json.loads(s) for s in (src/'selected.jsonl').read_text().splitlines()]
    labels=['R8-'+s for s in S]
    groups=[];raw=[];jack=[]
    with Path('r8-selection.txt').open('x') as log:
        for p in range(1,73):
            tags=[u['block'] for u in selected[p-1]['blocks']]
            block=subprocess.run([work/'r8',work],input=('\n'.join(tags)+'\n').encode(),stdout=subprocess.PIPE,check=True).stdout
            print(p,hashlib.sha256(block).hexdigest(),file=log,flush=True)
            record=np.frombuffer(block,dtype=dtype)
            m,ix=record['m'],record['ix']
            t=load(p)['draws']
            assert len(t)==len(record) and (np.bitwise_count(m)==6).all() and (np.diff(np.sort(m,axis=-1),axis=-1)!=0).all()
            assert (np.diff(np.sort(ix,axis=-1).astype(int),axis=-1)>0).all() and ix.max()<12000
            rawbits=np.uint64(1)<<(db[t-1,1:]-1).astype('u8')
            eq=np.bitwise_count(m&rawbits[:,:6].sum(-1)[:,None])
            bonus=(m&rawbits[:,6,None])!=0
            count=np.stack([x.sum(-1,dtype='u2') for x in (eq==3,eq==4,(eq==5)&~bonus,(eq==5)&bonus,eq==6)],-1)
            y=grade(m[np.arange(len(m))[:,None,None],ix],t)
            assert np.all(y<=count[:,None])
            for j in np.where(count[:,4])[0]:jack.append([p,int(t[j]),[labels[i] for i in np.where(y[j,:,4])[0]]])
            raw.append(count);groups.append(y)
            if p%12==0:print(now(),p,flush=True)
    with Path('results/r8.npz').open('xb') as f:
        np.savez_compressed(f,raw=np.concatenate(raw),counts=np.concatenate(groups))
    head=[['구간','방법','적중 묶음','분모','적중률%','당첨 게임','4등 이상','5등','4등','3등','2등','1등']]
    result={}
    for tag,a,b in [('탐색',0,6),('선별',6,12),('비교',12,36),('추가',36,72),('합산',12,72)]:
        y=np.concatenate(groups[a:b]);n=len(y)
        u=np.concatenate(raw[a:b])
        hits=(y.sum(-1)>0).sum(0);tot=y.sum(0,dtype=int)
        report=dict(pool=dict(mean=u.sum(-1).mean(),sd=u.sum(-1).std(ddof=1),pct3=(u[:,2:].sum(-1)>0).mean()*100,grades=u.sum(0,dtype=int)),models={})
        for j,name in enumerate(labels):
            report['models'][name]=dict(hits=hits[j],pct=hits[j]*100/n,grades=tot[j],upper=tot[j,1:].sum(),games=tot[j].sum())
            head.append([tag,name,hits[j],n,hits[j]*100/n,tot[j].sum(),tot[j,1:].sum(),*tot[j]])
        result[tag]=report
    table('상위보조-R8',head)
    save('r8.json',dict(results=result,first=jack))
if __name__=='__main__':run(Path(sys.argv[1]))
