from statistics_report import *
# Use complete trajectories from two seeds outside the boundary sample.
audit_names=['기존','G-fit','D-V','R32','R15','MS']
ix=[allnames.index(k) for k in audit_names]
rows=[['시드','회차','방식','20장','10장','30장','직전 자체 대비 결과 수','직전 합산 대비 결과 수']]
for p in [2102,2170]:
    g=np.concatenate([x['games'] for x in [load(p),secondary(p),refined(p)]],axis=1)
    z=np.concatenate([x['wins'] for x in [load(p),secondary(p),refined(p)]],axis=1)
    x=fixed(p)[:,3:23]
    with np.load(f'runs/{p}.npz') as f:anchors=f['anchor']
    s=StringIO()
    for i in range(150):
        print(p,i+1105,anchors[i],len(ix),*x[i],file=s)
        for j in ix:print(*z[i,j],*g[i,j],file=s)
    checked=subprocess.check_output(['./audit'],input=s.getvalue(),text=True).strip().splitlines()
    assert len(checked)==150*len(ix)
    prev={}
    for record in checked:
        seed,r,j,anchor,own,joint=map(int,record.split(','))
        assert seed==p and (own,joint)==tuple(z[r-1105,ix[j]]) and anchor==anchors[r-1105]
        changes=['',''] if j not in prev else [own-prev[j][0],joint-prev[j][1]]
        rows.append([seed,r,audit_names[j],anchor,own,joint,*changes])
        if r>1105 and audit_names[j] in ['G-fit','R32','R15']:assert changes[0]>=0
        prev[j]=(own,joint)
    print(p,len(checked),int(time.time()),flush=True)
writer('전회차확률검산',rows)
