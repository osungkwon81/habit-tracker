from panels import *
import runpy
def program(i):
    return SimpleNamespace(**runpy.run_path(str(here/f'case{i}.py'),run_name=f'trial{i}'))
def pair_rules(tag,n,m,gates):
    return [(f'{tag}-{x:03d}-{y:03d}-{z:02d}',x,y,z) for x in range(n) for y in range(n,n+m) for z in gates]
def needed(d,which):
    return list(range(len(d['hands']))) if which is None else sorted({ix for v in which for ix in d['rules'][v][1:3]})
def combo(b,options):
    arr=np.ascontiguousarray(options,dtype='i4')
    assert arr.shape==(len(options),8)
    dt=np.dtype([('seed','u8'),('h','u8',10),('j','u8',10),('fixed','u8',20),('menu','u8',(32,24))])
    x=np.empty(b.shape,dt)
    x['seed']=b.noise;x['h']=b.base[:,:,1];x['j']=b.base[:,:,2]
    x['fixed']=b.fixed;x['menu']=b.menu
    src=np.array([len(arr)],'i4').tobytes()+arr.tobytes()+x.tobytes()
    output=subprocess.check_output([str(here/'assemble')],input=src)
    cards=np.frombuffer(output,'u8').reshape(*b.shape,len(options),10)
    return cards
def direct(b,d,which):
    ix=needed(d,which)
    g=combo(b,[d['hands'][k] for k in ix])
    arms=[None]*len(d['hands'])
    for idx,k in enumerate(ix):arms[k]=g[:,:,idx]
    return arms,{}
def detail(b,g):
    confirm(g)
    parents=b.base[:,:,1:3]
    found=(g[:,:,:,None,None]==parents[:,:,None,:,:]).any(-1)
    assert found.any(2).all()
    new=~found.any(3)
    assert new.any(2).all()
    bank=b.menu.reshape(*b.shape,-1)
    for ix in range(b.n):
        assert (g[ix,:,:,None]==bank[ix,:,None,:]).any(-1)[new[ix]].all()
    assert not (g[:,:,:,None]==b.fixed[:,:,None,:]).any()
    return new
def sealed(j):
    p=ws.path(j);spec=read(p/'설정.json')
    for f,h in spec['proof'].items():assert sha(f)==h,f
    return spec
def chosen(j):
    p=ws.path(j);spec=sealed(j);q=read(p/'대표.json')
    assert q['settings']==sha(p/'설정.json') and spec['rules'][q['index']][0]==q['name']
    return spec,q
def replay(j,b):
    d,r=chosen(j)
    g,y=eng.replay(b,program(j),d,[r['index']])
    return g[:,:,0],y[:,:,0]
def register(j):
    d=program(j).design()
    assert len({r[0] for r in d['rules']})==len(d['rules'])
    p=ws.path(j);p.mkdir(exist_ok=True)
    files=['계획.md','시작.json','launch.py','kernel.py','assemble','assemble.cpp',*tools,f'case{j}.py',*d.get('sources',[])]
    if j>1:files.append(f'part{j-1}/판단.json')
    save(p/'설정.json',dict(stamp=stamp(),when=time.time(),stage=j,rank_methods=labels,proof={v:sha(v) for v in files},**d))
    print('registered',j,len(d['rules']),d['title'],stamp(),flush=True)
def fit(j,k):
    b=panel(k)
    d=sealed(j);p=ws.path(j)
    x=eng.train(b,program(j),d)
    worst=x['loo'].min(1)/b.n
    tier,s=eng.quality(worst)
    i=eng.order(worst)[0]
    tag='기본' if k==0 else '변경'
    eng.save_train(p,tag,x)
    rec=dict(stamp=stamp(),when=time.time(),rows=len(worst),different=len(np.unique(x['sig'])),id=d['rules'][i][0],totals=x['raw'][i],references=x['base'],pass2=int((tier>0).sum()),pass4=int((tier>1).sum()),setup=sha(p/'설정.json'),archive=sha(p/(tag+'.npz')),source=sha(f'cache/p{k}.npz'))
    save(p/(tag+'.json'),rec)
    print('single',k,rec['id'],rec['totals'],rec['pass2'],stamp(),flush=True)
def verify(j,k,d,i,x):
    b=panel(k);g,h=eng.replay(b,program(j),d,[i])
    g=g[:,:,0];h=h[:,:,0]
    assert np.array_equal(h,src.levels(g,b.win).max(-1))
    assert eng.fingerprint(h)==x['h'][i].tobytes().hex()
    new=detail(b,g)
    def stats(y):
        hit=y>0;links=hit[:,:-1]&hit[:,1:]
        return np.array([links.sum(),(y>=2).sum(),(links&(y[:,1:]>y[:,:-1])).sum(),hit.sum()])
    assert np.array_equal(stats(h),x['raw'][i])
    for z in range(3):
        a=b.ref[:,:,z];margin=stats(h)-stats(a)
        for t in range(100):
            h1=h.copy();h1[:,t]=0;r1=a.copy();r1[:,t]=0
            margin=np.minimum(margin,stats(h1)-stats(r1))
        assert np.array_equal(margin,x['loo'][i,z])
    r=src.levels(g,b.win)
    return dict(deck=eng.fingerprint(g),new=float(new.sum(2).mean()),newhits=int((new&(r>0)).sum()),newupper=int((new&(r>=2)).sum()),solo=int(((h>0)&(b.ref[:,:,1]==0)&(b.ref[:,:,2]==0)).sum()))
def select(j):
    d=sealed(j);p=ws.path(j)
    x=[]
    for v in ['기본','변경']:
        assert sha(p/(v+'.npz'))==read(p/(v+'.json'))['archive']
        x.append(eng.load_train(p,v))
    loss=np.minimum(x[0]['loo'],x[1]['loo'])
    worst=loss.min(1)/71
    level,score=eng.quality(worst)
    seq=eng.order(worst);i=int(seq[0])
    proof=[verify(j,k,d,i,x[z]) for z,k in enumerate([0,j])]
    joint=len(set(zip(x[0]['sig'].tolist(),x[1]['sig'].tolist())))
    wins=(loss[:,:,:2]>0).all(2).sum(0)
    rawpass=(np.minimum(x[0]['delta'],x[1]['delta'])[:,:,:2]>0).all((1,2)).sum()
    head=['후보','등급','점수',*['최저'+a for a in metric],*['기본'+a for a in metric],*['새원본'+a for a in metric]]
    write(p/'순위.csv',head,([d['rules'][z][0],level[z],round(score[z],8),*worst[z],*x[0]['raw'][z],*x[1]['raw'][z]] for z in seq))
    entry=dict(stamp=stamp(),when=time.time(),stage=j,index=i,rule=d['rules'][i],name=d['rules'][i][0],tier=level[i],score=score[i],totals=[z['raw'][i] for z in x],base=[z['base'] for z in x],low=[z['loo'][i] for z in x],robust=loss[i],proof=proof,settings=sha(p/'설정.json'),count=len(seq),unique=joint,any=rawpass,pass2=int((level>0).sum()),pass4=int((level>1).sum()),vs=wins,ranking=sha(p/'순위.csv'))
    save(p/'대표.json',entry)
    print('selected',entry['name'],entry['count'],joint,entry['pass2'],entry['pass4'],wins,entry['totals'],loss[i],stamp(),flush=True)
def cycle(j):
    register(j)
    fit(j,0)
    while not Path(f'cache/p{j}.json').is_file():
        if time.time()>start+1800*j+450:raise TimeoutError(j)
        time.sleep(4)
    fit(j,j);select(j)
if __name__=='__main__':cycle(int(sys.argv[1]))
