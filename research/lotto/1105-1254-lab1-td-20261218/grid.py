from finalists import *
def waitall(i):
    while not all(sel(t,i).with_suffix('.json').exists() for t in alltags):
        if time.time()>end-120:raise TimeoutError('input')
        time.sleep(3)
def evaluate(i,p):
    waitall(i)
    s,r=source(i);tr=old.truth();n=len(s)
    fixed=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3
    canonical={};stats={};summary=[]
    pref=['','추가'][i]
    path=out/(pref+'전체설정.csv')
    headers='설정 원본 같은최종선발 자체확률% 합산확률% 자체개선%p 합산개선%p 동반상승회 동반하락회 초기자체% 중기자체% 최근자체% 초기합산% 중기합산% 최근합산% 세구간동반상승 P유지 D유지 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산%'.split()
    with path.open('x',encoding='utf-8-sig',newline='') as stream:
        w=csv.writer(stream);w.writerow(headers)
        for label in alltags:
            t=origin(label);x=loadset(t,i)['options']
            q,meta=getsel(label,i)
            canon=np.sort(x['g'],axis=3)
            hits=np.bitwise_count(canon&tr[None,:,0,None,None]).max(-1)>=3
            cache={};rows=[];new=0;same=0;count=0
            # Equal rows mean the same 10 games for every draw and seed, ignoring their order.
            for j,(suffix,*_) in enumerate(rulesFor(label)):
                code=label+'-'+suffix;ref=meta['alias'][j]
                if ref not in cache:
                    idx=np.arange(n)[:,None],np.arange(150)[None,:],q[:,:,j]-5
                    a=meta['unique'][ref]
                    assert a['j']==j and ref==code
                    seq=canon[idx]
                    sig=hashlib.sha256(seq.tobytes()).digest()
                    if sig not in canonical:canonical[sig]=code;new+=1
                    alias=canonical[sig]
                    assert np.allclose(x['v'][idx].mean((0,1))*100/N,a['avg'],rtol=0,atol=1e-10)
                    win=hits[idx];solo=win&~fixed;pair=win|fixed
                    row=[alias,*a['avg'],*a['delta'],a['rise'],a['fall'],*np.asarray(a['period']).T.ravel(),a['both'],a['p'],a['d']]
                    for k in (50,100,150):
                        row.extend([win[:,-k:].mean()*100,solo[:,-k:].sum()/n,pair[:,-k:].mean()*100])
                    cache[ref]=row
                row=[code,t,*cache[ref]]
                assert len(headers)==len(row)
                rows.append(row);same+=int(row[15]);count+=int(min(row[5:7])>1e-11)
            w.writerows(rows)
            summary.append([label,t,len(rows),len(cache),new,same,count,meta['sd']])
            print(i,label,len(canonical),len(rows),same,count,int(time.time()),flush=True)
    table(pref+'설정수',['묶음 원본 설정수 묶음내선발수 처음나온선발수 세구간상승 두평균초과 이론편차'.split()]+summary)
    assert sum(k[2] for k in summary)==p['counts']['total']
    save(out/(pref+'설정수.json'),dict(when=time.time(),total=p['counts']['total'],unique=len(canonical),both=sum(k[5] for k in summary),digest=sha(path),meta=summary))
if __name__=='__main__':
    p=freezeplan()
    for i in range(2):evaluate(i,p)
