from restart_run import *
from statistics_report import allnames,readall,factor,writer
seq=list(range(2101,2172,5))
files=['ablation.md','memory-check.md','control.cpp','scratch/fit.inc','scratch/search.inc','scratch/relabel.inc','hybrid.cpp','control','control.py']
save('ablation/control.json',dict(seq=seq,files={s:sha(s) for s in files}))
vv=[];gg=[]
for p in seq:
    t=time.time()
    path=f'ablation/{p}.dat'
    subprocess.run(['./control',str(p),path],check=True)
    z=reload_test(p)
    for tag,ref in [('m',load(p)),('s',secondary(p)),('r',refined(p))]:
        assert np.array_equal(z[tag][:1],ref[:1])
    assert np.array_equal(load(p)['games'][:,[0,2]],z['m']['games'][:,[0,2]])
    g=np.concatenate([z[k]['games'] for k in 'msr'],axis=1)
    assert (np.bitwise_count(g)==6).all() and (np.diff(np.sort(g,axis=-1),axis=-1)>0).all()
    x=fixed(p)[:,3:23]
    assert not (g[:,:,:,None]==x[:,None,None,:]).any()
    scores=grade(g);verify_grades(g,scores)
    gg.append(scores);vv.append(np.concatenate([z[k]['wins'] for k in 'msr'],axis=1))
    save(f'ablation/{p}.json',dict(seed=p,files={path:sha(path)},ended=time.time()))
    print(p,round(time.time()-t,3),int(time.time()),flush=True)
grades,ref,*_=readall(seq)
delta=(ref-np.stack(vv))*factor
assert (delta[:,:,[0,2],:]==0).all()
fg=grades[:,:,:2].sum((2,3))>0
hist=grades[:,:,2:].sum(-1)>0;reset=np.stack(gg).sum(-1)>0
rows=[['방식','기간','자체 확률 차이%p','합산 확률 차이%p','자체 증가 시드','합산 증가 시드','자체 적중률 차이%p','합산 적중률 차이%p']]
for k,l in [('최근150',0),('최근100',50),('최근50',100)]:
    for j,name in enumerate(allnames):
        d=delta[:,l:,j].mean(1);a=hist[:,l:,j];b=reset[:,l:,j];base=fg[:,l:]
        rows.append([name,k,*d.mean(0),*(d>0).sum(0),100*(a.mean()-b.mean()),100*((a|base).mean()-(b|base).mean())])
writer('누적효과_15시드확인',rows)
