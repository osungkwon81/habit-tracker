from select10 import *
def apply(tag):
    start=time.monotonic()
    if tag=='build':
        n=1920
        files=[WORK/'build-0-64.binout']
        lo=64
    else:
        n=pack(tag);lo=0;files=[]
    with ThreadPoolExecutor(max_workers=2) as e:
        parts=[(j,min(n,j+128)) for j in range(lo,n,128)]
        files+=list(e.map(lambda job:run_part(tag,*job),parts))
    rec=np.concatenate([np.fromfile(x,dtype=OUT) for x in files]).reshape(n,129)
    idx=rec['picks'];cover=rec['cover']
    assert np.all(idx<260) and (np.diff(np.sort(idx,axis=-1),axis=-1)>0).all()
    pool,base=prior(tag)
    assert np.array_equal(idx[:,0],base['idx'][:,260])
    assert np.array_equal(cover[:,0],base['fair'][:,4])
    assert (cover[:,113:]>=cover[:,[0]]).all() and (cover[:,[128]]>=cover).all()
    g=base['poolGrade'][np.arange(n)[:,None,None],idx]
    assert np.array_equal(g[:,0],base['grades'][:,260])
    path=HERE/f'{tag}-blend.npz'
    with (WORK/path.name).open('xb') as f:
        np.savez_compressed(f,picks=idx,cover=cover,sim=rec['sim'],grades=g,rounds=pool['rounds'],panels=pool['panels'],
            inputs=freeze.sha(WORK/f'{tag}.dat'),source=freeze.sha(HERE/'combine.cpp'))
    with path.open('xb') as f:f.write((WORK/path.name).read_bytes())
    print(tag,n,'done',round(time.monotonic()-start,1),time.strftime('%H:%M:%S'),flush=True)
def train():
    apply('build')
    d=np.load(HERE/'build-blend.npz')
    gr=d['grades'];hits=(gr>0).any(axis=2)
    top=hits.sum(axis=0)
    splits=hits.reshape(4,4,120,129).sum(axis=(0,2))
    good=((gr>0)&(gr<5)).sum(axis=(0,2))
    arms=[max(range(i,i+16),key=lambda j:(top[j],splits[:,j].min(),good[j],-j)) for i in range(1,129,16)]
    jsonwrite('screening.json',dict(arms=arms,hits=top.tolist(),splits=splits.tolist(),high=good.tolist()))
    print('Representatives',[(int(i),int(top[i])) for i in arms],flush=True)
    apply('choose')
    val=np.load(HERE/'choose-blend.npz')
    p,c=prior('choose')
    h=(val['grades']>0).any(axis=2).reshape(4,2,100,129).sum(axis=(0,2))
    b=(c['grades'][:,[96,260]]>0).any(axis=2).reshape(4,2,100,2).sum(axis=(0,2))
    winner=max(arms,key=lambda i:((h[:,i]-b.max(axis=1)).min(),h[:,i].sum(),top[i],-i))
    jsonwrite('frozen.json',dict(primary=128,temporal=winner,sections=h.tolist(),references=b.tolist(),arms=arms,
        source={k:freeze.sha(HERE/k) for k in ['combine.cpp','계획.md','select10.py','evaluate.py','screening.json']},
        executable=freeze.sha(WORK/'combine')))
    print('Fixed',winner,h[:,winner].tolist(),b.tolist(),flush=True)
def load_frozen():
    f=json.loads((HERE/'frozen.json').read_text())
    for n,v in f['source'].items():assert freeze.sha(HERE/n)==v
    assert freeze.sha(WORK/'combine')==f['executable']
    return f
def rank(tags):
    g=np.concatenate([np.load(HERE/f'{tag}-blend.npz')['grades'] for tag in tags])
    hits=(g>0).any(axis=-1).sum(axis=0)
    upper=((g>0)&(g<5)).sum(axis=(0,2))
    return sorted(range(1,129),key=lambda i:(-int(hits[i]),-int(upper[i]),i)),hits
if __name__=='__main__':
    if sys.argv[2]=='initial':
        train()
        f=load_frozen()
        for tag in OLD:apply(tag)
        order,hits=rank(OLD)
        jsonwrite('rank32.json',dict(leader=order[0],order=order,hits=hits.tolist(),nBetter=int((hits[1:]>hits[0]).sum())))
        print('Previous 32 winner',order[0],hits[order[0]],'C260',hits[0],'M128',hits[128],flush=True)
    else:
        load_frozen()
        assert (HERE/'rank32.json').exists()
        for tag in sys.argv[2:]:apply(tag)
