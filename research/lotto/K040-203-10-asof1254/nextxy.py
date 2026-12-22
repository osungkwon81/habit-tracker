from bridge import *
def normal(q,tag,width):
    y=np.fromfile(tmp(q)/f'runs/{tag}/2101.bin',[('head','u1',40),('record',typ,width)])
    assert len(y)==151 and np.all(y['record']['v']>0)
    return y['record']
def build_grid(q,tag,program,code,width,quick,where):
    file=f'runs/{tag}/2101.bin'
    dest=loc(q,file)
    if not dest.exists():
        if quick:
            scratch=dest.with_suffix('.two')
            os.environ['K_LAST']='1'
            try:run(q,program,scratch,code,width,where=where)
            finally:os.environ.pop('K_LAST')
            earlier=(q/file).read_bytes()
            two=scratch.read_bytes()
            length=40+88*width
            assert len(earlier)==150*length and len(two)==2*length,(program,tag,len(two))
            assert earlier[-length:]==two[:length],(program,tag,'1254 mismatch')
            dest.write_bytes(earlier+two[length:])
        else:run(q,program,dest,code,width,where=where)
    confirm(q,file)
def onechoice(q,app,cfg,labels,chosen,items,key):
    target=loc(q,key+'.chosen')
    if not target.exists():
        pars=loc(q,key+'.params')
        lines=(q/cfg).read_text().splitlines()
        pars.write_text(''.join(lines[labels.index(label)]+'\n' for label in chosen))
        v=np.ascontiguousarray(items['v'],dtype='i4')
        raw=np.array([1,v.shape[1]],'i4').tobytes()+v.tobytes()
        subprocess.run([str(tmp(q)/app),str(pars),str(target)],input=raw,cwd=tmp(q),check=True)
    pick=np.fromfile(target,'u1').reshape(151,-1)
    assert pick.shape[1]==len(chosen)
    return items[np.arange(151)[:,None],pick]
if __name__=='__main__':
    names='YBCDEFGHIJKLMNOPQRST'
    meta={k:read(x/f'runs/{k}/plan.json') for k in names}
    for m in [206,236,251,259,264]:shutil.copyfile(x/f'state/{m}.tpl',loc(x,f'state/{m}.tpl'))
    apps=list(dict.fromkeys([v['program'] for v in meta.values()]+['choose','path_rules']))
    batch([(x,m) for m in apps])
    src=np.fromfile(tmp(x)/'state/2101.ref',typ).reshape(151,5)
    for tag,q in meta.items():
        build_grid(x,tag,q['program'],q['kind'],q['w'],tag not in 'JKS',x)
        if tag=='N':
            opt=np.concatenate([src[:,:4],normal(x,tag,56)],1)
            keys=['N-S910','N-T010','N-P018','N-S802']
            ext=np.concatenate([src[:,:4],onechoice(x,'choose','policies/cfg.txt',list(read(x/'policies/N0.json')['rows']),keys,opt,'N')],1)
            ext.tofile(loc(x,'state/2101.ext'));confirm(x,'state/2101.ext')
        if tag=='T':
            opt=np.concatenate([ext,normal(x,tag,64)],1)
            keys=['T-P01-60-6','T-D06-60-6']
            td=np.concatenate([ext[:,[0,3]],onechoice(x,'path_rules','연장/path.txt',list(read(x/'연장/policy/T0.json')['rows']),keys,opt,'T')],1)
            td.tofile(loc(t,'state/2101.td'));confirm(t,'state/2101.td')
