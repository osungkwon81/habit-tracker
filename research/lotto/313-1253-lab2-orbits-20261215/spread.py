from distribution import *
from analysis import confidence
variants=['F52-3','F52-4','F52-5','F52-6','G52-3','G52-4','F260-3','T260-4']
def grade(tickets,t):
    row=db[t-1]
    bits=np.uint64(1)<<(row[:,1:]-1).astype('u8')
    ball=bits[:,:6].sum(-1)[:,None,None]
    bonus=bits[:,6,None,None]
    a=np.bitwise_count(tickets&ball);b=(tickets&bonus)!=0
    return np.stack([c.sum(-1,dtype='u1') for c in (a==3,a==4,(a==5)&~b,(a==5)&b,a==6)],axis=-1)
def main(work):
    lock('spread-lock.json',{},['spread.cpp','spread.py','spread.sha256','분산보조.md','experiment.json',work/'spread'])
    matrix=[json.loads(s) for s in (src/'selected.jsonl').read_text().splitlines()]
    groups=[];spans=[]
    def block(e):
        tag=e['block'];file=work/f'wide-{tag}.bin'
        assert not file.exists() and sha(work.parent/f'raw-{tag}.dat')==e['raw']
        subprocess.run([work/'spread',work,tag],check=True)
        return file
    with ThreadPoolExecutor(4) as pool,Path('spread-hashes.txt').open('x') as log:
        for p in range(1,73):
            files=list(pool.map(block,matrix[p-1]['blocks']))
            for file in files:print(sha(file),file.name,file=log)
            log.flush()
            v=np.concatenate([np.fromfile(f,'<u8').reshape(-1,88,10) for f in files])
            assert (np.bitwise_count(v)==6).all()
            a,b=np.triu_indices(10,k=1);assert (np.bitwise_count(v[:,:,a]&v[:,:,b])<=1).all()
            z=load(p);c=grade(v,z['draws'])
            assert (c[...,1:].sum(-1)<=1).all()
            assert (c.reshape(len(v),11,8,5)<=z['raw'][:,:,None]).all()
            groups.append(c);spans.append(np.bitwise_count(np.bitwise_or.reduce(v,-1)))
            if p%6==0:print(now(),p,flush=True)
    with Path('results/spread.npz').open('xb') as f:
        np.savez_compressed(f,counts=np.concatenate(groups),span=np.concatenate(spans))
    out={}
    names=[p+'-'+tag+'V' for p in P for tag in variants]
    rows=[['구간','방식','적중 묶음','분모','적중률%','당첨 게임','4등 이상','5등','4등','3등','2등','1등','사용 번호 수 평균','A 대비 적중률%p','A 대비 4등 이상 게임 수 차이']]
    for tag,a,b in [('탐색',0,6),('선별',6,12),('비교',12,36),('추가',36,72),('합산',12,72)]:
        hist=np.stack(groups[a:b]);span=np.stack(spans[a:b])
        match=[cases.index(n[:-1]+'A') for n in names]
        samples=[load(p) for p in range(a+1,b+1)]
        reference=np.stack([y['counts'].reshape(len(y['draws']),748,5)[:,match] for y in samples])
        app=np.stack([y['controls'][:,0] for y in samples])
        n=hist.shape[0]*hist.shape[1];out[tag]={}
        hits=(hist.sum(-1)>0).sum((0,1));z=hist.sum((0,1),dtype=int);base=reference.sum((0,1),dtype=int)
        for j,k in enumerate(names):
            summary=dict(hits=hits[j],pct=hits[j]*100/n,games=z[j].sum(),upper=z[j,1:].sum(),grades=z[j],used=span[:,:,j].mean())
            if tag=='합산':summary['vs_app']=confidence(hist[:,:,j],app);summary['vs_A']=confidence(hist[:,:,j],reference[:,:,j])
            out[tag][k]=summary
            rows.append([tag,k,hits[j],n,summary['pct'],summary['games'],summary['upper'],*z[j],summary['used'],summary['pct']-100*(reference[:,:,j].sum(-1)>0).mean(),summary['upper']-base[j,1:].sum()])
    table('분산추가-88',rows);save('spread.json',out)
if __name__=='__main__':main(Path(sys.argv[1]))
