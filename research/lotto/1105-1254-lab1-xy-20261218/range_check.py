from jobs import *
def front(t,i,partial=False):
    folder=Path('runs')/t
    if partial:
        meta=read(folder/'plan.json')
        files=[folder/f'{k}.bin' for k in groups[i] if (folder/f'{k}.json').exists()]
        if not files:return None
        ind=[groups[i].index(int(f.stem)) for f in files]
        a=np.stack([np.fromfile(f,dataType(meta['w'])) for f in files])
    else:
        ind=range(len(groups[i]));a=load(t,i)
    s,r=source(i)
    x=a['options']['v'];z=a['basis']
    ref=r['v'][ind];b=ref[:,:,3]
    c=x-b[:,:,None];valid=(c>=0).all(-1)
    assert valid.any(-1).all()
    improve=(c>0).all(-1).any(-1)
    cap=np.where(valid[...,None],c,0).max(2)
    combined=(c[:,:,:,0]+c[:,:,:,1]*8)
    p=np.where(valid,combined,-100000000).argmax(2)
    j0=np.arange(len(ind))[:,None],np.arange(150)[None,:],p
    d=c[j0];v=x[j0]
    rec=dict(n=len(ind),sigma=np.sqrt(z['second'].mean()/N-mu**2),high=cap.mean((0,1))*100/N,strict=improve.sum(),gap=d.mean((0,1))*100/N,degree=np.sqrt(z['usage'].mean()/45),maxCore=z['keep'].max(),avgCore=z['keep'].mean(),latest=np.where(valid,x[:,:,:,1],0).max(2)[:,100:].mean()*100/N,topX10=(c[:,:,:,1]+b[:,:,1,None]-ref[:,:,2,None,1]).max(2).mean()*100/N)
    return rec
if __name__=='__main__':
    for tag in sys.argv[1]:
        if not Path('runs/'+tag+'/plan.json').exists():continue
        q=front(tag,0,True)
        if q:print(tag,q['n'],round(float(q['sigma']),3),q['maxCore'],q['strict'],q['high'].round(5),q['gap'].round(5),round(float(q['latest']),5))
