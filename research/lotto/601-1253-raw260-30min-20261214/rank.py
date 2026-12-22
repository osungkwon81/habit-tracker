from run import *
import csv
C=np.dtype([('idx','<u2',260),('pre','<u2',10),('m','<u2',10)])
def stream(tag,p,lo,hi,cases,targets=()):
    assert sorted(set(cases))==cases
    begin=time.monotonic()
    keys=sorted(set(k//10 for k in cases))
    groups={k:[v for v in cases if v//10==k] for k in keys}
    dtype=np.dtype([(str(k),[('raw','<u8',12000),('picks',C,len(groups[k]))]) for k in keys])
    n=(hi-lo+1)*4
    size=len(cases)
    games=np.empty((n,size,2,10),'u8')
    raw=np.empty((n,len(keys),5),'u2')
    stage=np.empty((n,size,5),'u2')
    rawhash=[]
    rounds=np.tile(np.arange(lo,hi+1),4)
    def groupCounts(x):
        return np.stack([(x==i).sum(axis=-1) for i in (5,4,3,2,1)],-1)
    for j in range(4):
        seq=slice(j*(hi-lo+1),(j+1)*(hi-lo+1))
        file=WORK/f'{tag}-{p+j}.raw'
        assert file.stat().st_size==dtype.itemsize*(hi-lo+1)
        data=np.memmap(file,dtype=dtype,mode='r')
        batch=rounds[seq]
        pos=0
        for s,k in enumerate(keys):
            u=data[str(k)]
            y=u['picks']
            segment=slice(pos,pos+len(groups[k]))
            raw[seq,s]=groupCounts(results(u['raw'],batch))
            assert (y['idx']<12000).all() and (np.diff(np.sort(y['idx'],axis=-1),axis=-1)>0).all()
            g=u['raw'][np.arange(len(batch))[:,None,None],y['idx']]
            rawhash.append([j+p,k,checked(u['raw'].tobytes()),checked(g.tobytes())])
            stage[seq,segment]=groupCounts(results(g,batch))
            for slot,col in enumerate(['pre','m']):
                ix=y[col]
                assert (ix<260).all() and (np.diff(np.sort(ix,axis=-1),axis=-1)>0).all()
                games[seq,segment,slot]=np.take_along_axis(g,ix,axis=2)
            for m,ident in enumerate(groups[k]):
                if ident in targets:
                    rec=np.fromfile(WORK/f'{tag}C{ident}-{p+j}.in',RECS)
                    assert np.array_equal(rec['balls'],g[:,m])
                    assert np.array_equal(rec['seed'],[seed_for(j+p,int(r)) for r in batch])
            pos+=len(groups[k])
    grades=results(games,rounds)
    assert (np.diff(np.sort(games,axis=-1),axis=-1)>0).all() and (np.bitwise_count(games)==6).all()
    assert np.all(stage.sum(axis=-1)[:,:,None]>=(grades>0).sum(-1))
    sha={str(p):v for p,v in enumerate(rawhash)}
    with (HERE/f'{tag}-pools.json').open('x') as f:json.dump(sha,f,indent=1)
    if 0 in keys and lo==1001:
        with np.load(HERE/f'ref{p}.npz') as ref:assert np.array_equal(raw[:,keys.index(0)].sum(-1),ref['raw'])
    save(tag,keys=keys,cases=cases,rounds=rounds,raw=raw,stage=stage,grades=grades,games=games)
    print('graded',tag,n*size,'pairs',round(time.monotonic()-begin,2),time.strftime('%H:%M:%S'),flush=True)
def name(c):
    return f'R{c//10:02d}S{c%10}'
def ranked(a):
    return np.array([(a<v).sum()+0.5*((a==v).sum()-1) for v in a])/(len(a)-1)
def stats(pool,sel):
    raw=pool['raw'][sel].sum(-1).mean(0)
    prizes=pool['grades'][sel,:,1,:]
    hits=(prizes>0).any(-1).mean(0)
    cards=pool['stage'][sel].sum(-1).mean(0)
    weight=ranked(raw).repeat(8)+ranked(hits)
    return {c:(hits[j],raw[c//10],weight[j]/2,cards[j]) for j,c in enumerate(ALL)}
def order(info,x,criteria):
    return sorted(x,key=lambda c:(-info[c][criteria],-info[c][0],-info[c][1],c))
def lock():
    with np.load(HERE/'train.npz') as pool:
        a=stats(pool,pool['rounds']<=900)
        ranks=order(a,ALL,1)
        bestRaw=list(dict.fromkeys(k//10 for k in ranks))[:4]
        shortlistSet=set(order(a,ALL,0)[:8]+order(a,ALL,2)[:8])
        for k in bestRaw:shortlistSet.update(order(a,[c for c in ALL if c//10==k],0)[:2])
        b=stats(pool,pool['rounds']>900)
        selected=[order(b,shortlistSet,j)[0] for j in range(3)]
    frozen={'roles':['final','raw','both'],'shortlist':sorted(shortlistSet),'leaders':selected,
        'source':{f.name:checked(f.read_bytes()) for f in [HERE/v for v in ['계획.md','screening.cpp','deep.cpp','rank.py','train.npz']]},
        'time':time.strftime('%Y-%m-%d %H:%M:%S %z')}
    with (HERE/'locked.json').open('x') as f:json.dump(frozen,f,indent=2,ensure_ascii=False)
    with (HERE/'선발.csv').open('x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['케이스','탐색_최종비율','탐색_원본','탐색_평균순위점수','탐색_후보','선별대상','선별_최종비율','선별_원본','선별_평균순위점수','선별_후보','선정'])
        for c in ALL:w.writerow([name(c),*a[c],int(c in shortlistSet),*b[c],int(c in selected)])
    print('eligible',len(shortlistSet),'leaders',[(name(c),np.round(b[c],4).tolist()) for c in selected],flush=True)
if __name__=='__main__':
    stream('train',2,601,1000,ALL)
    lock()
