from spread import *
def review(work):
    names=['D21-12','D29-34','D23-30','R3-G52-5A','H-P21','R5-F52-5V']
    assert cases[5*68+8]==names[3] and cases[10*68+1]==names[4]
    direct=[21*64+10,29*64+28,23*64+24]
    lock('review-lock.json',dict(names=names),['review.cpp','review.py',work/'review',work/'ranges'])
    with np.load('results/spread.npz') as v:wide=v['counts'][:,58]
    grades=[];areas=[];usage=[];rare=[]
    tags=[json.loads(s) for s in (src/'selected.jsonl').read_text().splitlines()]
    offset=0
    for p in range(1,73):
        keys=[e['block'] for e in tags[p-1]['blocks']]
        subprocess.run([work/'review',work],input='\n'.join(keys)+'\n',text=True,check=True)
        subprocess.run([work/'ranges',work],input='\n'.join('review-'+k for k in keys)+'\n',text=True,check=True)
        def combine(prefix,dtype,columns):
            return np.concatenate([np.fromfile(work/(prefix+key+'.bin'),dtype=dtype).reshape(-1,len(names),columns) for key in keys])
        t=combine('screen-review-','<u8',10)
        x=combine('span-review-','<i4',3)
        a=load(p);size=len(t)
        g=grade(t,a['draws'])
        with np.load(src/f'results/score-{p:02d}.npz') as z:assert np.array_equal(z['final'][:,direct],g[:,:3])
        assert np.array_equal(a['counts'].reshape(size,748,5)[:,[5*68+8,10*68+1]],g[:,3:5])
        assert np.array_equal(wide[offset:offset+size],g[:,5])
        for k,i,j in zip(*np.where(g[:,:,3:])):rare.append([names[i],int(a['draws'][k]),p,2-int(j)])
        offset+=size
        grades.append(g);areas.append(x);usage.append(np.bitwise_count(np.bitwise_or.reduce(t,axis=-1)))
        if p%12==0:print(now(),p,flush=True)
    stages={}
    for label,a,b in [('탐색',0,6),('선별',6,12),('비교',12,36),('추가',36,72),('합산',12,72)]:
        y=np.stack(grades[a:b]);x=np.stack(areas[a:b]);u=np.stack(usage[a:b])
        baseline=np.stack([load(p)['controls'][:,0] for p in range(a+1,b+1)])
        stages[label]={}
        for j,n in enumerate(names):
            g=y[:,:,j];hits=(g.sum(-1)>0).sum()
            stages[label][n]=dict(pct=100*hits/g.shape[0]/g.shape[1],hits=hits,upper=g[...,1:].sum(dtype=int),grades=g.sum((0,1),dtype=int),games=g.sum(dtype=int),
              used=u[:,:,j].mean(),fair=x[:,:,j].mean((0,1))/81450.6,vs_app=confidence(g,baseline))
    save('review.json',dict(stages=stages,events=rare))
if __name__=='__main__':review(Path(sys.argv[1]))
