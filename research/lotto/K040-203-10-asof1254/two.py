from bridge import *
q=np.loadtxt(tmp(c)/'fixed/2101.tsv',dtype='u8',usecols=range(33))
inp=np.empty(151,dtype=[('seed','u8'),('anchor','u8',20),('games','u8',(4,10)),('wins','i4',(4,2))])
inp['seed']=q[:,2];inp['anchor']=q[:,3:23]
one=np.fromfile(tmp(a)/'runs/2101.dat',dt(29,64))
two=np.fromfile(tmp(a)/'refined/2101.dat',dt(10,32))
three=np.fromfile(tmp(j)/'runs/2101.dat',dt(8,16))
def combine(field):return np.concatenate([one[field][:,[0,2]],two[field][:,[6,0,1,2,3,4,5]],three[field]],1)[None]
js=defs(j,'select_joint.py','from generate import *','def run(seq,tag):',dict(get=lambda _: (q,one,two,three)))
pick,counts=js.choose([2101])
ids=[js.names.index(n) for n in ['기존','R32','S1','F32']]
for field in ('games','wins'):
    inp[field]=combine(field)[0,np.arange(151)[:,None],pick[0][:,ids]]
inp.tofile(loc(u,'runs/2101.in'));confirm(u,'runs/2101.in')
for model,b,name in [(u,'fusion','runs/2101.dat'),(u,'near','runs/2101.alt'),(l,'swap','runs/2101.bin')]:
    if not (tmp(model)/name).exists():run(model,b)
    confirm(model,name)
fresh=np.fromfile(tmp(u)/'runs/2101.dat',dt(12,16))
sf=defs(u,'choose.py','from generate import *','def run(seq,key):',dict(get=lambda _:inp,new=lambda _:fresh))
_,sel=sf.choose([2101]);b4=sel[:,:,sf.names.index('B4')]
ns=['기존','R32','B4','L2','S1','F32']+[n for n in sf.forms if n!='L2']+['A1','A2','A3','A4','W9','W8','W7','U9','U8','U7']
near=np.fromfile(tmp(u)/'runs/2101.alt',dt(4,8))
swap=np.fromfile(tmp(l)/'runs/2101.bin',dt(6,0))
def values(field):
    idx=np.broadcast_to([sf.pool.index(n) if n!='B4' else 0 for n in ns[:17]],(151,17)).copy();idx[:,2]=b4[0]
    return np.concatenate([np.concatenate([inp[field],fresh[field]],1)[np.arange(151)[:,None],idx],near[field],swap[field]],1)
v,g=values('wins').astype('i8'),values('games')
same=(g[:,:,:,None]==g[:,3,None,None,:]).any(-1).sum(-1)
names=['기존','R32','L2','L72','L73']+[n for n in ns if n not in ('기존','R32','L2')]
ix=np.broadcast_to([ns.index(n) if n in ns else 0 for n in names],(151,len(names))).copy()
for pos in (3,4):
    for r in range(151):
        av,uv=v[r].T
        same0=same[r];good=(av>=av[3])&(uv>=uv[3])&(same0>=7)
        level=0
        if r:
            diff=(v[r]-v[r-1,ix[r-1,pos]]).min(1)
            level=(diff>0).astype(int)+(diff>=0).astype(int)
        ix[r,pos]=np.where(good,(level*12+(same0 if pos==3 else 0))*10**14+uv*10**7+av,-1).argmax()
ref=np.empty(151,dtype=[('g','u8',(3,10)),('v','i4',(3,2))])
sv=v[np.arange(151)[:,None],ix].astype('i4');sg=g[np.arange(151)[:,None],ix]
ref['g']=sg[:,2:5];ref['v']=sv[:,2:5];ref.tofile(loc(d,'state/2101.ref'));confirm(d,'state/2101.ref')
with np.load(d/'state/main.npz') as file:
    assert np.array_equal(file['g'][0],sg[:150]) and np.array_equal(file['v'][0],sv[:150])
np.savez(tmp(d)/'prior.npz',g=sg,v=sv)
println('frozen',sg.shape)
