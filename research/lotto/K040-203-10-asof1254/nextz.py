from nexttd import *
def chooser(q,app,owner,tag,items,cfg=None,extra=None):
    dst=loc(owner,tag+'.'+app)
    if not dst.exists():
        pars=owner/f'sel/{app}.txt'
        if cfg is not None:
            assert cfg in pars.read_text().splitlines()
            pars=dst.with_suffix('.'+app+'-params')
            pars.write_text(cfg+'\n')
        a=items['v']
        if extra is not None:
            a=np.empty(151,[('v','i4',(items.shape[1],2)),('ix','u1',298)])
            a['v']=items['v'];a['ix']=extra
        buf=np.array([1,items.shape[1]],'i4').tobytes()+a.tobytes()
        subprocess.run([str(tmp(q)/app),str(pars),str(dst)],input=buf,check=True)
    return np.fromfile(dst,'u1').reshape(151,-1)
def pick(owner,tag,ref,opt,cfg):
    q=np.concatenate([ref[:,:5],opt],1)
    extra=np.concatenate([chooser(t,name,owner,tag,q) for name in ('pair','ledger')],1)+2
    assert extra.shape==(151,298)
    merged=np.concatenate([ref[:,:7],opt],1)
    ix=chooser(hz,'vote',owner,tag,merged,cfg,extra)
    return merged[np.arange(151)[:,None],ix]
def clone():
    dest=loc(z,'state/2101.replay')
    if not dest.exists():run(z,'clone',dest,153,96,where=x)
    assert dest.read_bytes()==(tmp(t)/'runs/Z/2101.bin').read_bytes()
    path='state/2101.replay.core'
    assert (tmp(z)/path).read_bytes().startswith((z/path).read_bytes())
def complete():
    batch([(hz,'mix'),(hz,'vote'),(z,'clone'),(z,'zfocus'),(z,'slope')])
    ref=np.fromfile(tmp(hz)/'state/2101.bin',typ).reshape(151,7)
    with ThreadPoolExecutor(2) as worker:
        a1=worker.submit(clone)
        build_grid(hz,'B','mix',read(hz/'runs/B/plan.json')['kind'],96,False,x)
        a1.result()
    h1=pick(hz,'H',ref,normal(t,'H',96),'5 0 45 30000 1800')
    b1=pick(hz,'B',ref,normal(hz,'B',96),'5 1 30 900 120')
    r9=np.concatenate([ref,h1,b1],1)
    r9.tofile(loc(z,'state/2101.bin'));confirm(z,'state/2101.bin')
    assert 'V' in read(z/'보완완료.json')['tags']
    plan=read(z/'runs/V/plan.json')
    assert plan['hashes']['zfocus.cpp']==sha(z/'zfocus.cpp')
    tag=plan['kind']
    check=tmp(z)/'runs/V/2101.bin'
    if check.exists() and not check.read_bytes().startswith((z/'runs/V/2101.bin').read_bytes()):
        check.rename(check.with_suffix('.preliminary'))
    build_grid(z,'V','zfocus',tag,96,False,x)
    v=pick(z,'V',r9,normal(z,'V',96),'5 1 30 900 120')
    opt=normal(t,'Z',96)
    ix=chooser(z,'slope',z,'Z',np.concatenate([r9,opt],1),'4 30 180 5')
    s4=opt[np.arange(151)[:,None],ix-7]
    ref5=np.concatenate([r9[:,[0,7,8]],v,s4],1)
    ref5.tofile(loc(s,'state/2101.ref'));confirm(s,'state/2101.ref')
if __name__=='__main__':complete()
