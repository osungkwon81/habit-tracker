from score_pool import *
packs=['UFKGCHLVP','AER','X']
def check(part):
    seq=groups[int(part=='extra')];n=len(seq);pre='' if part=='main' else '추가'
    s=original(part);tr=truth();combinedwins=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(2)>=3
    data=read(result/(pre+'요약.json'))
    w=read(result/'선발확정.json')
    for k,h in w['digest'].items():assert sha(k)==h
    slots0={};cnt=0
    for pack in packs:
        path=Path('audit')/pack
        test=read(path/(part+'.json'));assert sha('rescore.cpp')==test['source'] and sha('rescore')==test['program']
        g=[]
        for u,h,c in test['results']:
            source=path/f'{u}.dat'
            assert sha(source)==h
            g.append(np.fromfile(source,'u1').reshape(150,-1,5))
            cnt+=c
        g=np.stack(g);b=0
        for t in pack:
            length=test['widths'][t]
            slots0[t]=g[:,:,b:b+length].copy()
            z=grids(t,part)
            assert np.array_equal(grade(z['items']['g'],tr),slots0[t])
            assert (z['count']==12000).all()
            b+=length
        assert b==g.shape[2]
    marks=np.concatenate([grade(s['refs']['g'],tr)]+[slots0[t] for t in order],axis=2)
    lut={};offset=4
    for t in order:lut[t]=offset;offset+=slots0[t].shape[2]
    labels=get_detail(w)
    assert labels[:4]==ref
    h=selected_h(part,lut,labels)
    idx=np.arange(n)[:,None,None],np.arange(150)[None,:,None],h
    labelscores=marks[idx]
    without=~combinedwins
    by={k:j for j,k in enumerate(labels)}
    for j,k in enumerate(labels):
        for title,lo,hi in bands:
            a=labelscores[:,lo:hi,j]
            selfwin=a.max(-1)>0;extra=selfwin&without[:,lo:hi]
            b=data['details'][k]['bins'][title]
            assert np.array_equal(a.sum((0,1)),b['grades'])
            assert [int(selfwin.sum()),int(extra.sum()),int(extra.sum()+(~without[:,lo:hi]).sum())]==[b['h'],b['b'],b['j']]
    with (result/(pre+'단독당첨회차.csv')).open(encoding='utf-8-sig') as f:
        solo=list(csv.reader(f))[1:]
    assert len(solo)==len(by)*n
    for key,u,r50,r100,r150,s0,c0,raw in solo:
        i=seq.index(int(u));j=by[key]
        win0=labelscores[i,:,j].max(-1)>0
        t=np.flatnonzero(win0&without[i])+1105
        assert list(map(int,raw.split()))==list(t)
        assert [int(r50),int(r100),int(r150),int(s0),int(c0)]==[(t>=1205).sum(),(t>=1155).sum(),len(t),win0.sum(),(win0|combinedwins[i]).sum()]
    with (result/(pre+'전체설정.csv')).open(encoding='utf-8-sig') as f:
        summary=list(csv.reader(f))[1:]
    assert len(summary)==4+w['counts']['total']
    values={r[0]:r for r in summary}
    for k in labels:
        q=data['details'][k]
        assert np.allclose(q['mean'],np.array(values[k][2:4],float),atol=1e-10)
        for j,span in enumerate([50,100,150]):
            z=q['bins']['최근'+str(span)]
            assert np.allclose([z['p'],z['solo'],z['jp']],np.array(values[k][17+3*j:20+3*j],float),atol=1e-10)
    print(part,cnt,len(summary),len(solo),time.time(),flush=True)
    return dict(count=cnt,cases=len(summary),details=labels,rows=len(solo),seed=n)
if __name__=='__main__':
    out={}
    for part,pre in [('main',''),('extra','추가')]:
        while not ((result/(pre+'요약.json')).exists() and (Path('audit/X')/(part+'.json')).exists()):
            if time.time()>1797596150:raise TimeoutError(part)
            time.sleep(5)
        out[part]=check(part)
    save(result/'전체검산.json',dict(checked=out,time=time.time()))
