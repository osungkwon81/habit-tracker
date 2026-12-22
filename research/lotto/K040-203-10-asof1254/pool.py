from bridge import *
def prefix(q,tag,field,n):
    path=f'runs/{tag}/2101.bin'
    pre=(q/path).read_bytes()
    new=(tmp(q)/path).read_bytes()
    assert len(pre)==150*n and len(new)==2*n,(tag,len(pre),len(new),n)
    assert pre[-n:]==new[:n],(tag,'1254 mismatch')
    return pre+new[n:]
def combine(picks,choices):
    return choices[np.arange(151)[:,None],picks]
def execute():
    order='UFAKGCHLPVERX'
    meta={tag:read(p/f'runs/{tag}/plan.json') for tag in order}
    jobs=list(dict.fromkeys((p,h['program']) for h in meta.values()))
    batch(jobs+[(p,'policy')])
    shutil.copyfile(p/'runs/recipe.tsv',loc(p,'runs/recipe.tsv'))
    raw=np.fromfile(tmp(p)/'state/2101.in',[('seed','u8'),('anchor','u8',20),('fixed','i4'),('r','i4'),('refs',typ,4)])
    units=[raw['refs']]
    for tag,desc in meta.items():
        path=f'runs/{tag}/2101.bin';dest=loc(p,path)
        if not dest.exists():run(p,desc['program'],desc['id'],desc['width'],path)
        dtype=np.dtype([('sum','u1',24),('options',typ,desc['width'])])
        full=prefix(p,tag,path,dtype.itemsize)
        units.append(np.frombuffer(full,dtype)['options'])
    g=np.concatenate(units,1)
    v=np.ascontiguousarray(g['v'])
    scores=loc(p,'scores');scores.write_bytes(np.array([1,v.shape[1]],'i4').tobytes()+v.tobytes())
    pars=(p/'rules/X_main.params').read_text().splitlines()
    keys=['X-SN10','X-SN01','X-SN02']
    loc(p,'params').write_text('\n'.join(pars[i] for i in [9,0,1])+'\n')
    if not loc(p,'pick').is_file():subprocess.run(['./policy','scores','params','pick','1'],cwd=tmp(p),check=True)
    a0=np.fromfile(tmp(p)/'pick','u2').reshape(151,3)
    refs=np.concatenate([raw['refs'][:,[0,3]],combine(a0,g)],axis=1)
    refs.tofile(loc(x,'state/2101.ref'));confirm(x,'state/2101.ref')
if __name__=='__main__':execute()
