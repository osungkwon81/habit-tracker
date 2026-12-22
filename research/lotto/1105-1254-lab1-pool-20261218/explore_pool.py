from batch_pool import *
def grids(tag,part,subset=None):
    d=Path('runs')/tag;plan=read(d/'plan.json')
    k=plan['width'];seq=groups[int(part=='extra')]
    if subset:seq=seq[:subset]
    else:assert read(d/(part+'.json'))['seq']==seq
    records=[]
    for u in seq:
        info=read(d/f'{u}.json')
        assert sha(d/f'{u}.bin')==info['sha']
        records.append(np.fromfile(d/f'{u}.bin',dtype(k)))
    return np.stack(records)
def analyze(tag,subset):
    z=grids(tag,'main',subset)
    r=original('main')[:len(z)]['refs']['v'][:,:,3,None]
    x=z['items']['v'];b=x-r;eligible=(b>=0).all(3)
    dom=np.where(eligible[:,:,:,None],b,0)
    main=np.where(eligible,b.min(-1)*1000000.0+b[:,:,:,1],0).argmax(2)
    sec=dom[np.arange(len(z))[:,None],np.arange(150)[None,:],main]
    print(tag,len(z),'actual',np.round(x.mean((0,1)).max(0)*100/N,5),'possible',np.round(x.max(2).mean((0,1))*100/N,5),'both beat',round((b>0).all(3).any(2).mean()*100,2),'wins',np.round(sec.mean((0,1))*100/N,6),'maxgains',np.round(dom.max(2).mean((0,1))*100/N,6),flush=True)
if __name__=='__main__':
    for item in sys.argv[1:]:
        tag,n=item.split('/')
        analyze(tag,int(n))
