from quota import *
from audit_run import check_set,brute
def analyze(tags,section):
    grade=[];area=[];sub=[];raw=[];labels=['현행 균형형','기존 B032 + M021','기존 B032 + Z1']
    for rate in RATES:
        for comp in LABELS[:2]:labels.append(f'H{rate:02d} + '+comp)
    details=json.loads((HERE/'quota-lock.json').read_text())
    for name,digest in details['sources'].items():assert checked((HERE/name).read_bytes())==digest
    leaders=[3+2*z+m for m,z in enumerate(details['chosen'])]
    total=0;full=0
    for tag in tags:
        p,a,b,old=EXT[tag]
        with np.load(HERE/('early-ref.npz' if tag=='early' else f'ref{p}.npz')) as base,np.load(HERE/f'h{tag}-inputs.npz') as inp,np.load(HERE/f'h{tag}-out.npz') as out:
            rounds=inp['rounds'];n=len(rounds)
            assert np.array_equal(rounds,out['rounds']) and np.array_equal(rounds,base['rounds'])
            assert np.array_equal(inp['raw'],base['raw'])
            g=out['grades'].reshape(n,16,10);m=out['games'].reshape(n,16,10);f=out['fair'].reshape(n,16)
            total+=check_set(m,g,rounds)
            r=np.arange(16)
            index=(87*r+11)%n
            brute(m[index,r],f[index,r]);full+=len(r)
            grade.append(np.concatenate((base['grades'][:,:3],g),1))
            area.append(np.concatenate((base['fair'][:,:3],f),1))
            sub.append(np.concatenate((base['stage'][:,[0,1,1]],np.repeat(inp['stage'].sum(-1),2,axis=1)),axis=1))
            raw.append(inp['raw'])
    g=np.concatenate(grade);f=np.concatenate(area);s=np.concatenate(sub);r=np.concatenate(raw)
    hit=(g>0).any(-1)
    data=[]
    parts=[(section,slice(None)),(section+' 시드2',slice(253 if section=='1001~1253' else 280))]
    if section=='1001~1253':parts.append((section+' 시드74~93',slice(1012,None)))
    for title,cut in parts:
        for j,name in enumerate(labels):
            status='대조' if j<3 else '선발' if j in leaders else '구조 비교' if j==10 else '참고'
            cnt=['']*3 if j<3 else quotas(RATES[(j-3)//2])
            data.append([title,name,status,*cnt,len(g[cut]),round(r[cut].mean(),6),round(s[cut,j].mean(),6),hit[cut,j].sum(),
                round(hit[cut,j].mean()*100,6),*[(g[cut,j]==k).sum() for k in [5,4,3,2,1]],
                round(f[cut,j].mean()*100/D,6),round((g[cut,j]>0).mean()*100,6)])
    if section=='1001~1253':
        rows=[['후보','기준','차이%p','95하한','95상한','48보정하한','48보정상한']]
        key=list(product(range(3,19),range(3)))
        arr=np.stack([((hit[:,j].astype(float)-hit[:,k])*100).reshape(-1,253).mean(0) for j,k in key],1)
        rng=np.random.default_rng(2026121403)
        boot=[]
        for _ in range(200):
            idx=rng.integers(0,253,(1000,253))
            w=np.bincount((np.arange(1000)[:,None]*253+idx).ravel(),minlength=253000).reshape(1000,253)
            boot.append(w@arr/253)
        band=np.quantile(np.concatenate(boot),[.025,.975,.025/48,1-.025/48],axis=0).T
        for x,(j,k) in enumerate(key):rows.append([labels[j],labels[k],*np.round([arr[:,x].mean(),*band[x]],6)])
        saveCsv('원본고정구간',rows)
    return data,{'section':section,'grades':total,'full':full}
if __name__=='__main__':
    late,one=analyze([f'x{p}' for p in P],'1001~1253')
    early,two=analyze(['early'],'321~600')
    saveCsv('원본고정비교',[['기간','방법','구분','핵심2개','핵심4개','핵심5개','묶음수','원본평균','260평균','적중수','최종적중률%','5등','4등','3등','2등','1등','공정추첨 적중범위%','게임당적중률%'],*late,*early])
    with (HERE/'quota-audit.json').open('x') as f:json.dump([one,two],f)
    best=max(late[3:19],key=lambda v:v[10])
    for v in late[:19]:
        if v==best or v[2]!='참고':print(v[1],*v[8:17])
    print('earlier',[(v[1],float(v[10])) for v in early[:19] if v[2]!='참고'])
