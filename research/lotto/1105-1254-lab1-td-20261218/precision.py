from crosscheck import *
def likelihood(i):
    chosen=[r[0] for r in rows(out/'사후조건대조.csv')]
    pre=['','추가'][i]
    s,x=source(i);truth=old.truth()[:,0]
    fixed=np.bitwise_count(s['anchor']&truth[None,:,None]).max(2)>=3
    ref=np.bitwise_count(x['g']&truth[None,:,None,None]).max(-1)>=3
    anchors=ref[:,:,2:];n=len(s)
    # All 150 paired differences are first averaged within draw, not within ticket.
    body=[]
    for tag in dict.fromkeys(k[0] for k in chosen):
        z=loadset(origin(tag),i)['options']
        ix,meta=getsel(tag,i)
        names0=[v[0] for v in rulesFor(tag)]
        hits=np.bitwise_count(z['g']&truth[None,:,None,None]).max(-1)>=3
        w=np.arange(n)[:,None],np.arange(150)[None,:]
        for k in chosen:
            if k[0]!=tag:continue
            col=names0.index(k[2:])
            m=hits[(*w,ix[:,:,col]-5)]
            test=[]
            for j in range(2):
                for b in [False,True]:
                    delta=(m.astype('i4')-anchors[:,:,j])
                    if b:delta[fixed]=0
                    values=delta.mean(0)*100
                    test.append(ci(values,62720*12))
            body.append([k,*[q for z0 in test for q in z0]])
    assert len(body)==len(chosen)
    head=['설정']+[u+y for u in ['P자체','P합산','D자체','D합산'] for y in ['차이%p','하한95','상한95','보정하한','보정상한']]
    table(pre+'사후차이구간',[head]+body)
    x0=np.array([r[1:] for r in body]).reshape(len(body),4,5)
    print(i,(x0[:,:,1]>0).sum(0),(x0[:,:,3]>0).sum(0),x0[:,:,3].max(0),flush=True)
    return dict(before=(x0[:,:,1]>0).sum(0),after=(x0[:,:,3]>0).sum(0),largestLower=x0[:,:,3].max(0))
if __name__=='__main__':
    stats=[likelihood(i) for i in range(2)]
    save(out/'사후불확실성.json',dict(time=time.time(),stats=stats,proof=sha('precision.py')))
