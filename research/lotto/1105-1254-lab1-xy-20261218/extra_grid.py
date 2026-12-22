from extra_score import *
def compute(p,i):
    s,r=source(i);tr=old.truth();n=len(r);idx=np.arange(n)[:,None],np.arange(150)[None,:]
    fixed=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3
    repo={};records=[];counts={}
    for t in menu:
        x=load(t,i)['options']
        ix,meta=readset(t,i)
        canon=np.sort(x['g'],axis=3)
        hits=np.bitwise_count(x['g']&tr[None,:,0,None,None]).max(-1)>=3
        cached={}
        for j,(k,v) in enumerate(meta['rows'].items()):
            sig=v['seq']
            if sig not in cached:
                at=(*idx,ix[:,:,j])
                hashed=hashlib.sha256(canon[at].tobytes()).hexdigest()
                alias=repo.setdefault(hashed,k)
                assert np.allclose(x['v'][at].mean((0,1))*100/N,v['mean'],atol=1e-10,rtol=0)
                win=hits[at];joint=win|fixed
                z=[alias,*v['mean'],*v['delta'],v['up'],v['down'],v['x1'],v['ncheck'],v['nboth'],*np.asarray(v['period']).T.ravel(),v['short']]
                for span in [50,100,150]:
                    a=win[:,-span:];b=joint[:,-span:]
                    z.extend([a.mean()*100,(b&~fixed[:,-span:]).sum()/n,b.mean()*100])
                cached[sig]=z
            records.append([k,*cached[sig]])
        counts[t]=len(cached)
        print(t,i,len(repo),len(records),int(time.time()),flush=True)
    pre=['','추가'][i]
    assert len(records)==p['counts']['all']
    header='방식 동일선발기준 자체% 합산% N자체차%p N합산차%p 동반상승 동반하락 X01동시유지 N동시유지 N동시초과 초기자체% 중간자체% 최근자체% 초기합산% 중간합산% 최근합산% 연속동반상승 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산%'.split()
    assert all(len(z)==len(header) for z in records)
    extended(pre+'전체설정',[header]+records)
    save(ext/(pre+'설정수.json'),dict(total=len(records),unique=len(repo),bySource=counts,rising=sum(int(z[17]) for z in records),proof=sha(ext/(pre+'전체설정.csv'))))
if __name__=='__main__':
    p=waitExt()
    for i in range(2):compute(p,i)
