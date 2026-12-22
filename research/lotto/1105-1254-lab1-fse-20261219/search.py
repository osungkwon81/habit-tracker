from sources import *
import runpy
def phase(j):
    return SimpleNamespace(**runpy.run_path(str(root/f'route{j}.py'),run_name=f'fse_rule_{j}'))
def sealed(j):
    p=ws.path(j)
    config=read(p/'조건.json')
    assert all(sha(f)==v for f,v in config['proof'].items())
    return config
def chosen(j):
    d=sealed(j)
    res=read(ws.path(j)/'선발.json')
    assert res['id']==d['rules'][res['index']][0] and res['settings']==sha(ws.path(j)/'조건.json')
    return d,res
def register(j):
    d=phase(j).design()
    assert len({x[0] for x in d['rules']})==len(d['rules'])
    p=ws.path(j);p.mkdir(exist_ok=True)
    files=['계획.md','시작.json','makepools.py','sources.py','search.py',f'route{j}.py',*d.get('sources',[])]
    if j>1:files.append(f'part{j-1}/판단.json')
    save(p/'조건.json',dict(when=time.time(),stamp=stamp(),stage=j,proof={f:sha(f) for f in files},**d))
    print('설계',j,d['name'],len(d['rules']),stamp(),flush=True)
def calc(b,mod,d,indices=None):
    masks,h,flags,pos,codes=eng.prepare(b,mod,d,indices)
    arr=np.array([x[1:] for x in d['rules']]) if indices is None else np.array([d['rules'][i][1:] for i in indices])
    arr[:,:2]=pos[arr[:,:2]]
    fn=getattr(mod,'route',eng.router)
    if indices is not None:
        outcome,sel=fn(b,h,arr,flags)
        cards=masks[np.arange(b.n)[:,None,None],np.arange(b.length)[None,:,None],sel]
        assert np.array_equal(rank(cards,b.win).max(3),outcome)
        return cards,outcome
    assert b.length==100 and b.n==71
    R=eng.aggregate(b.r[:,:,:4])
    totals=[];loss=[];ids=[];trace=[]
    for i in range(0,len(arr),640):
        outcome,sel=fn(b,h,arr[i:i+640],flags)
        counts=eng.aggregate(outcome)
        _,worst=eng.margins(counts,R)
        totals.append(counts.sum(0));loss.append(worst)
        v=codes[np.arange(b.n)[:,None,None],np.arange(b.length)[None,:,None],sel]
        for q,y in ((v,ids),(outcome,trace)):
            y.extend(hashlib.sha256(part.tobytes()).digest() for part in np.ascontiguousarray(q.transpose(2,0,1)))
        if i%12800==0:print('계산',b.k,i+len(outcome[0,0]),len(arr),stamp(),flush=True)
    return dict(raw=np.concatenate(totals),base=R.sum(0),worst=np.concatenate(loss),id=np.array(ids,dtype='V32'),trace=np.array(trace,dtype='V32'))
def repeat(j,b):
    d,w=chosen(j)
    v,h=calc(b,phase(j),d,[w['index']])
    return v[:,:,0],h[:,:,0]
def segment(j,k):
    b=panel(k)
    p=ws.path(j)
    d=sealed(j)
    data=calc(b,phase(j),d)
    tag='기본' if k==0 else '재생성'
    eng.save_train(p,tag,data)
    w=data['worst'].min(1)/b.n
    c,points=eng.quality(w)
    ix=eng.order(w)[0]
    v=dict(when=time.time(),stamp=stamp(),source=sha(f'cache/store{k}.npz'),settings=sha(p/'조건.json'),file=sha(p/(tag+'.npz')),count=len(w),unique=len(np.unique(data['id'])),pass2=int((c>0).sum()),pass4=int((c==2).sum()),top=d['rules'][ix][0],totals=data['raw'][ix],base=data['base'],worst=data['worst'][ix])
    save(p/(tag+'.json'),v)
    print('단일',v['stamp'],v['count'],v['unique'],v['pass2'],v['top'],v['totals'],flush=True)
def verify(b,j,d,i,data):
    v,h=calc(b,phase(j),d,[i])
    y=h[:,:,0];cards=v[:,:,0]
    assert hashlib.sha256(y.tobytes()).digest()==data['trace'][i].tobytes()
    confirm(cards)
    def counts(h):
        a=h>0
        pair=a[:,1:]&a[:,:-1]
        return np.array([pair.sum(),(h>=2).sum(),(pair&(h[:,1:]>h[:,:-1])).sum(),a.sum()])
    assert np.array_equal(data['raw'][i],counts(y))
    for a in range(4):
        ref=b.r[:,:,a]
        worst=counts(y)-counts(ref)
        for k in range(100):
            z=y.copy();x=ref.copy();z[:,k]=0;x[:,k]=0
            worst=np.minimum(worst,counts(z)-counts(x))
        assert np.array_equal(worst,data['worst'][i,a]),(worst,data['worst'][i,a])
    return eng.fingerprint(cards)
def choose(j):
    p=ws.path(j);d=sealed(j)
    data=[];both=[]
    for name in ('기본','재생성'):
        m=read(p/(name+'.json'))
        assert m['file']==sha(p/(name+'.npz')) and m['settings']==sha(p/'조건.json')
        x=eng.load_train(p,name);data.append(x)
        both.append(x['worst'])
    worst=np.minimum(*both)
    w=worst.min(1)/71
    cats,scores=eng.quality(w)
    seq=eng.order(w)
    i=int(seq[0])
    deck=[verify(panel(k),j,d,i,data[a]) for a,k in enumerate((0,j))]
    counts=((worst[:,:,:2]>0).all(2)).sum(0)
    joint=len(set(zip(data[0]['id'].tolist(),data[1]['id'].tolist())))
    head=['후보','등급','점수',*['최저'+q for q in metric],*['기본'+q for q in metric],*['재생성'+q for q in metric],*[f'{ref}_최저{q}' for ref in refs for q in metric]]
    write(p/'비교.csv',head,([d['rules'][a][0],cats[a],round(scores[a],7),*w[a],*data[0]['raw'][a],*data[1]['raw'][a],*worst[a].ravel()] for a in seq))
    full=np.stack([x['raw'][:,None,:]-x['base'][None] for x in data])
    result=dict(stage=j,when=time.time(),stamp=stamp(),name=d['name'],id=d['rules'][i][0],index=i,rule=d['rules'][i],count=len(w),unique=joint,pass2=int((cats>0).sum()),pass4=int((cats==2).sum()),score=scores[i],tier=cats[i],vs=counts,full=int((full[:,:,:,:2]>0).all((0,2,3)).sum()),raw=[x['raw'][i] for x in data],references=[x['base'] for x in data],worst=[x['worst'][i] for x in data],blend=worst[i],digest=deck,settings=sha(p/'조건.json'),table=sha(p/'비교.csv'))
    save(p/'선발.json',result)
    print('선발',result['id'],result['count'],joint,result['pass2'],result['pass4'],result['vs'],result['raw'],result['blend'],stamp(),flush=True)
def start_round(j):
    register(j)
    segment(j,0)
    while not Path(f'cache/store{j}.json').is_file():
        if time.time()>start+1800*j+240:raise TimeoutError(j)
        time.sleep(4)
    segment(j,j)
    choose(j)
if __name__=='__main__':start_round(int(sys.argv[1]))
