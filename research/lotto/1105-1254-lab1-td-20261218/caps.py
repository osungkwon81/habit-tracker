from rules import *
def maxmin(raw,reference):
    v=raw.reshape(-1,raw.shape[2],2)
    low=0;high=1000000
    best=None
    for it in range(21):
        k=(low+high)//2
        a=v[:,:,0].astype('i8')*k+v[:,:,1].astype('i8')*(1000000-k)
        j=a.argmax(1);z=v[np.arange(len(a)),j].mean(0)-reference
        bound=float(a.max(1).sum()-reference.dot([k,1000000-k])*len(a))*100/(N*len(a)*1000000)
        if best==None or bound<best[0]:best=(bound,k)
        if z[0]>z[1]:high=k
        else:low=k
    return best
def certify(v,target):
    # Nonnegative weights make each limit valid even for rules chosen with hindsight.
    assert v.shape[1]==150
    a=v[:,:50];b=v[:,50:100];c=v[:,100:]
    chronological=np.concatenate([a,c,c],axis=1)
    normal,w=maxmin(v,target)
    joint,k=maxmin(chronological,target)
    assert all(0<=x<=1000000 for x in [w,k])
    wv=np.asarray([k,1000000-k],'i8')
    high=((chronological@wv).max(axis=2).mean()/1e6-target.dot(wv)/1e6)*100/N
    assert abs(high-joint)<1e-10
    return [normal,w/1e6,joint,k/1e6]
def caps(seq,i):
    z=source(i)[1]['v'][:,:,2:4]
    target=z.mean((0,1)).max(0)
    mid=z[:,50:100].mean((0,1)).max(0)
    rows=[];allcases=[]
    for tag in seq:
        v=loadset(tag,i)['options']['v']
        size=1+int((v[:,:,:,0]!=v[:,:,:1,0]).sum(2).max())
        v=v[:,:,:size].copy()
        allcases.append(v)
        if tag in 'TU' and tag=='U':assert np.array_equal(allcases[0],v)
        row=[tag,*certify(v,target),*maxmin(v[:,100:],mid),*v[:,100:].max(2).mean((0,1))*100/N]
        row[6]/=1e6
        rows.append(row)
        if tag in 'TG':print(tag,i,row,time.time(),flush=True)
    v=np.concatenate(allcases,axis=2)
    # A larger union containing every shortlist, including those in different sources.
    flat=v.reshape(-1,v.shape[2],2);merged=np.zeros((len(flat),128,2),dtype='i4')
    for idx,f in enumerate(flat):
        k=0;joint=0
        for q in np.lexsort((-f[:,1],-f[:,0])):
            if f[q,1]<=joint:continue
            joint=f[q,1];merged[idx,k]=f[q];k+=1
        merged[idx,k:]=merged[idx,0]
    merged=merged.reshape(len(z),150,128,2)
    c=1+int((merged[:,:,:,0]!=merged[:,:,:1,0]).sum(2).max())
    v=merged[:,:,:c].copy()
    last=['전체',*certify(v,target),*maxmin(v[:,100:],mid),*v[:,100:].max(2).mean((0,1))*100/N]
    last[6]/=1e6;rows.append(last)
    print(i,'upper',last,time.time(),flush=True)
    table(['','추가'][i]+'가능범위',['원본 전체최소개선상한%p 자체가중치 동반상승최소개선상한%p 자체가중치2 중간대비최근최소개선상한%p 자체가중치3 최근자체최대% 최근합산최대%'.split()]+rows)
    return rows
if __name__=='__main__':
    tags=sys.argv[1]
    q=[caps(tags,i) for i in range(2)]
    save(out/'가능범위.json',dict(data=q,tags=tags,source=sha('caps.py'),when=time.time()))
