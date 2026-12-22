from engine import *
from types import SimpleNamespace
ids4=[6,57,54,9,76]
ids5=[2,79,31,91,6,94,122]
rawnames=['W','S','FW30','C','D','E']+['D'+str(i) for i in ids4]+['E'+str(i) for i in ids5]
def required():
    return ['contest.py','splice','splice.cpp','restore','restore.cpp','spectrum','spectrum.cpp']+sum(([f'phase{k}.py',f'part{k}/점검.json',f'part{k}/설정.json'] for k in (3,4,5)),[])
def setup(b):
    name=f"basis/{b.regime}-{b.n}-{b.length}-{b.seed[0]}"
    stored=Path(name+'.npz');digest=Path(name+'.json')
    contacts=dict(salt=fingerprint(b.salt),deck=fingerprint(b.g),labels=rawnames,code=sha('contest.py'))
    if digest.is_file():
        v=read(digest)
        assert v['settings']==contacts and sha(stored)==v['archive']
        with np.load(stored) as z:return z['cards']
    rows=[b.wcard,b.scard,b.fcard];extra=[]
    for k in [3,4,5]:
        conf=read(path(k)/'설정.json');ix=read(path(k)/'점검.json')['best']
        m=getphase(k)
        a,f=m.build(b,conf,[ix] if k==3 else None)
        _,p,q,g=conf['rules'][ix]
        arms=np.stack([a[p],a[q]],2)
        grades=np.stack([levels(y,b.win).max(-1) for y in [a[p],a[q]]],axis=2)
        h,choice=router(b,grades,np.array([[0,1,g]]),f)
        card=take(arms,choice[:,:,0])
        if b.length==100 and b.regime in (0,k):
            rec=read(path(k)/(('기본' if not b.regime else '재생성')+'검산.json'))
            assert fingerprint(card)==rec['replay']
        rows.append(card)
        for j in ids4 if k==4 else ids5 if k==5 else []:extra.append(a[j].copy())
        del a
    y=np.stack(rows+extra,axis=2)
    assert y.shape==(*b.shape,len(rawnames),10)
    with stored.open('xb') as fp:np.savez_compressed(fp,cards=y)
    save(digest,dict(time=time.time(),settings=contacts,archive=sha(stored)))
    return y
if __name__=='__main__':
    Path('basis').mkdir()
    save('사전선택지.json',dict(when=time.time(),scope='마지막 구간에서 비교할 W와 S와 기존 결합 규칙의 선택지만 첫 100회에 한해 정리한다. 4, 5구간의 대표가 기준보다 연속과 상위를 모두 늘리지 못해 두 후보의 장단점을 섞는다. 마지막 구간의 후보 선발과 결과 비교는 예정된 시각 이후에 한다.',files={i:sha(i) for i in required()}))
    for k in range(6):
        b=Bank(k);a=setup(b);print(k,a.shape,stamp(),flush=True);del b,a
