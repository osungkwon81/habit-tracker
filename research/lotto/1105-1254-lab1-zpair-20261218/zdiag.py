from zpick import *
import struct
decoder=struct.Struct('<5Qiii')
def check(t,i):
 n=len(groups[i]);m,kind,size=(arms|focus)[t]
 data=load(t,i);a=data['options'];ix,params=get(t,i)
 eligible=np.zeros((n,150,96),'u1')
 counts=np.zeros((n,150,4),'i4')
 for j,k in enumerate(groups[i]):
    name=Path(f'runs/{t}/{k}.bin.pairs')
    assert sha(name)==read(f'runs/{t}/{k}.json')['pairs']
    blob=name.read_bytes();off=0
    for u in range(150):
        *pairs,actual,aimed,total=decoder.unpack_from(blob,off);off+=decoder.size
        assert size<=actual<=12000 and 0<=aimed<=size and 0<=total<=size
        assert sum(x.bit_count() for x in pairs)==10 and sum(pairs).bit_count()==10
        counts[j,u]=[actual,aimed,total,0]
        if total:
            entries=struct.unpack_from(f'<{total}Q',blob,off);off+=8*total
            assert len(set(entries))==total and all(any(x&y==y for y in pairs) for x in entries)
            hit=np.isin(a['g'][j,u],entries)
            eligible[j,u]=hit.sum(-1)
            counts[j,u,3]=len(np.unique(a['g'][j,u][hit]))
    assert off==len(blob)
 fn=Path(f'sel/{t}{i}.reach')
 with fn.open('xb') as fp:eligible.tofile(fp)
 s,r=source(i);v=a['v'];target=r['v'][:,:,7:9].mean((0,1)).max(0)*100/N
 frontier=(v[...,0]+3*v[...,1]).max(2)
 with Path(f'sel/{t}{i}.max').open('xb') as fp:frontier.tofile(fp)
 y=frontier.reshape(n,3,50).mean((0,2))*100/N
 upper=((y[0]+2*y[2])/3-target[0])/3
 comp=load('Z',i)['options'] if t!='Z' else a
 refs=get('Z',i)[0]
 pos=np.arange(n)[:,None],np.arange(150)[None,:]
 fixed={}
 for k in base[1:]:
    c=[r[0] for r in read('sel/등록.json')['rules']].index(k[2:])
    g=a['g'][(*pos,ix[:,:,c]-7)];q=comp['g'][(*pos,refs[:,:,c]-7)]
    fixed[k]=dict(changed=(np.sort(g,axis=-1)!=np.sort(q,axis=-1)).any(-1).sum(),retained=eligible[(*pos,ix[:,:,c]-7)].sum())
 different=np.any(a!=comp,axis=2).sum()
 reached=np.take_along_axis(eligible,ix-7,2).sum((0,1))
 stats=dict(when=time.time(),type=[m,kind,size],count=n*150,matched=counts[:,:,0].mean(),guided=counts[:,:,1].mean(),eligible=counts[:,:,2].sum(),survived=counts[:,:,3].sum(),maxfinal=reached.max(),changed=different,ref=fixed,maxima=y,cap=upper,goal=target,proof=sha(fn),top=sha(f'sel/{t}{i}.max'))
 save(f'sel/{t}{i}.diag',stats)
 print(t,i,stats['eligible'],stats['survived'],stats['maxfinal'],different,round(upper,7),int(time.time()),flush=True)
if __name__=='__main__':
 while True:
    pending=[(t,i) for t in arms|focus for i in [0,1] if path(t,i).with_suffix('.json').exists() and not Path(f'sel/{t}{i}.diag').exists()]
    if pending:
        for t,i in pending:check(t,i)
    elif (out/'후보확정.json').exists():break
    elif time.time()>end-120:raise TimeoutError('diag')
    else:time.sleep(2)
