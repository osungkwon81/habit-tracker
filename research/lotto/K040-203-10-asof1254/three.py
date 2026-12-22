from bridge import *
seq=[(d,m) for m in ['exchange','refine','subsets','walk','radius','selector']]+[(e,m) for m in ['swaps','walk','policy']]
def inputarea():
    q=np.loadtxt(tmp(c)/'fixed/2101.tsv',dtype='u8',usecols=range(33))
    fn=tmp(c)/'anchors.cpp'
    fn.write_text('#include "exact.hpp"\nint main(){tables();for(auto r:fixed(2101)){Exclusion a;a.attach(r.anchor);int n=a.exact();cout<<n<<"\\n";}}')
    build((c,'anchors')) if False else subprocess.run(['c++','-O3','-std=c++20',str(fn),'-o',str(tmp(c)/'anchors')],check=True)
    area=np.array(subprocess.check_output([str(tmp(c)/'anchors')],cwd=tmp(c)).split(),dtype='i4')
    with np.load(d/'state/main.npz') as old:assert np.array_equal(old['fixed'][0],area[:150])
    np.save(tmp(c)/'anchor.npy',area)
def update(q,tags,tasks,v,g,area):
    main=q==d
    for tag,model in zip(tags,tasks):
        fn=f'runs/{tag}/2101.bin'
        f0=loc(q,fn)
        if not f0.exists():run(q,model,fn)
        confirm(q,fn)
        y=np.fromfile(f0,typ).reshape(151,-1)
        v=np.concatenate([v,y['v']],1);g=np.concatenate([g,y['g']],1)
    match=lambda idx:(g[:,:,:,None]==g[:,idx,None,None,:]).any(-1)
    if main:
        y=match(3);z=np.stack([match(2).sum(-1),y.sum(-1),(y&match(4)).sum(-1)],2)
        params=[[len(g[0]),1,7,b] for b in [2,21]]
    else:
        y=match(4);z=np.stack([y.sum(-1),match(3).sum(-1),(y&match(3)).sum(-1)],2)
        params=[[0,7,0,1],[0,7,2,10]]
    loc(q,'cfg').write_text(''.join(' '.join(map(str,row))+'\n' for row in params))
    with loc(q,'grid').open('wb') as buff:
        np.array([1,len(g[0])],'i4').tofile(buff)
        np.concatenate([v,z],-1).astype('i4').tofile(buff)
        area.tofile(buff)
    if not (tmp(q)/'pick').exists():
        subprocess.run([str(tmp(q)/('selector' if main else 'policy')),'cfg','grid','pick']+(['limit'] if main else []),cwd=tmp(q),check=True)
    pick=np.fromfile(tmp(q)/'pick','u1' if main else 'u2').reshape(151,2)
    idx=(np.arange(151)[:,None],pick)
    return v,g,v[idx],g[idx]
if __name__=='__main__':
    batch(seq)
    if not (tmp(c)/'anchor.npy').exists():inputarea()
    area=np.load(tmp(c)/'anchor.npy')
    with np.load(tmp(d)/'prior.npz') as buf:v,g=buf['v'],buf['g']
    v,g,q,b=update(d,'ABCDE',[m for _,m in seq[:5]],v,g,area)
    r=np.empty(151,[('g','u8',(3,10)),('v','i4',(3,2))])
    r['g']=np.concatenate([g[:,2:3],b[:,::-1]],1)
    r['v']=np.concatenate([v[:,2:3],q[:,::-1]],1)
    r.tofile(loc(e,'state/2101.ref'));confirm(e,'state/2101.ref')
    v=np.concatenate([v[:,[0,3,4]],q,v[:,2:]],1);g=np.concatenate([g[:,[0,3,4]],b,g[:,2:]],1)
    v,g,q,b=update(e,'XW',['swaps','walk'],v,g,area)
    orig=np.loadtxt(tmp(c)/'fixed/2101.tsv',dtype='u8',usecols=range(33))
    raw=np.empty(151,[('seed','u8'),('anchor','u8',20),('fixed','i4'),('r','i4'),('refs',typ,4)])
    raw['seed']=orig[:,2];raw['anchor']=orig[:,3:23];raw['fixed']=area;raw['r']=orig[:,0]
    raw['refs']['g']=np.concatenate([g[:,[0,4]],b],1)
    raw['refs']['v']=np.concatenate([v[:,[0,4]],q],1)
    raw.tofile(loc(p,'state/2101.in'));confirm(p,'state/2101.in')
