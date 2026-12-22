from stats10 import *
NEW=[f'p{i}' for i in range(34,66,4)]
GROUPS={'old32':OLD,'new32':NEW,'all64':OLD+NEW,'audit8':['p66','p70']}
def read(fp):return json.loads((HERE/fp).read_text())
def combine_supplement(name):
    tags=GROUPS[name]
    groups=[]
    for tag in tags:
        start=time.time()
        while not (HERE/f'{tag}-deep.npz').exists():
            if time.time()-start>570:raise TimeoutError(tag)
            time.sleep(4)
        old=np.load(HERE/f'{tag}-blend.npz')
        x=np.load(HERE/f'{tag}-extra.npz')
        pool,base=prior(tag)
        raw=[np.load(HERE/f'{tag}-{suffix}.npz') for suffix in ['rare','deep']]
        rows={k:np.concatenate([v[k] for v in raw],axis=1) for k in ['picks','cover','grades','sim','size']}
        games=pool['group'][np.arange(len(rows['cover']))[:,None,None],rows.pop('picks')]
        rows['tested']=np.stack([v['nodes'] for v in raw],axis=1)
        rows['eligible']=(base['poolGrade']>0).any(axis=1)
        rows['base']=base['fair'][:,4]
        rows['structural']=np.stack([old['cover'][:,128],x['cover'][:,2],rows['cover'][:,0],rows['cover'][:,2]],axis=1)
        rows['match']=np.bitwise_count(games&WIN[pool['rounds']-1,None,None]).sum(axis=-1)
        pairs=np.zeros_like(rows['match'])
        for k in range(1,10):
            n=np.bitwise_count(games[:,:,k,None]&games[:,:,:k]).astype('i2')
            pairs+=((n*(n-1))//2).sum(axis=-1).astype(pairs.dtype)
        rows['reuse']=pairs
        rows['refHit']=(base['grades'][:,[260,96,0,262,263]]>0).any(axis=-1)
        rows['shared']=np.stack([(games[:,:,:,None]==pool['group'][np.arange(len(games))[:,None],base['idx'][:,i]][:,None,None,:]).sum(axis=(2,3)) for i in [96,260]],axis=2)
        groups.append(rows)
    r={k:np.concatenate([v[k] for v in groups]) for k in groups[0]}
    assert np.all(np.diff(r['structural'],axis=1)>=0)
    assert (r['cover']>=r['base'][:,None]).all()
    scores={}
    for j,label in enumerate(['Y1','Y2','Z1','Z2']):
        gr=r['grades'][:,j]
        h=(gr>0).any(axis=1)
        first=(gr[:,:5]>0).any(axis=1)
        cov=r['cover'][:,j];diff=cov-r['base']
        byseed=h.reshape(-1,253).sum(axis=1)
        row=dict(hits=int(h.sum()),pct=100*h.mean(),cond=100*h.sum()/r['eligible'].sum(),grade5to1=[int((gr==k).sum()) for k in range(5,0,-1)],
            first=int(first.sum()),second=int(h.sum()-first.sum()),winningTickets=int((gr>0).sum()),winPerGamePct=100*(gr>0).mean(),
            fairPct=cov.mean()/81450.6,vsC260pp=diff.mean()/81450.6,fairWTL=[int(f(diff,0).sum()) for f in [np.greater,np.equal,np.less]],
            unique=r['size'][:,j].mean(),full45=int((r['size'][:,j]==45).sum()),reusedPairs=r['reuse'][:,j].mean(),
            meanMatched=r['match'][:,j].mean()/10,bySeed=byseed.tolist(),seedSDpp=byseed.std(ddof=1)/2.53,
            meanOverlapWith096_260_app=r['shared'][:,j].mean(axis=0).tolist(),
            simPct=(r['sim'][:,j].mean(axis=0)/5.12).tolist(),minDelta=int(diff.min()),maxDelta=int(diff.max()))
        scores[label]=row
    h=np.column_stack([r['refHit'],(r['grades'][:,2,:]>0).any(axis=-1)])
    compare=bootstrap(h,5,[0,1,2,3,4])
    compare=dict(zip(['C260','C096','B032','현행 균형형','앱 자동'],compare.values()))
    out=dict(methods=scores,simultaneousZ1=compare,steps=r['tested'].mean(axis=0).tolist(),
        levelImproved=(np.diff(r['structural'],axis=1)>0).sum(axis=0).tolist())
    print(name,[(k,v['hits'],round(v['fairPct'],5),v['fairWTL']) for k,v in scores.items()],flush=True)
    jsonwrite(name+'-aux.json',out)
if __name__=='__main__':
    for name in sys.argv[2:]:combine_supplement(name)
