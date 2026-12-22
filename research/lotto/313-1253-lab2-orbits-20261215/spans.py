from study import *
def main(work,last):
    fixed=read('fixed.json')['ids']
    winners=list(read('best.json')['ids'].values())
    ids=list(dict.fromkeys(fixed+winners+[cases.index(s) for s in ['C-P21','C-V21','R5-균등분산','R5-P21','R5-V21']]))
    names=[cases[i] for i in ids]
    lock('area-selection.json',dict(ids=ids,names=names),['spans.py','rebuild.cpp','ranges.cpp','fixed.json','best.json',work/'rebuild',work/'ranges'])
    num=0;arr=[];spans=[]
    flags=np.uint64(1)<<(db[:,1:]-1).astype('u8')
    balls=flags[:,:6].sum(-1)
    for p in range(13,last+1):
        tags=[f'{p}-{a}-{min(a+49,1253)}' for a in range(1001,1254,50)]
        for key in tags:
            evidence=read('results/locked/'+key+'.json')
            assert sha(work/('select-'+key+'.part'))==evidence['selection']
            assert sha(work.parent/('raw-'+key+'.dat'))==evidence['input']
        for cmd in ([work/'rebuild',work,*map(str,ids)],[work/'ranges',work]):
            subprocess.run(cmd,text=True,input='\n'.join(tags)+'\n',check=True)
        def combine(prefix,dtype,cols):
            return np.concatenate([np.fromfile(work/(prefix+'-'+key+'.bin'),dtype=dtype).reshape(-1,len(ids),cols) for key in tags])
        ticket=combine('screen','<u8',10)
        area=combine('span','<i4',3)
        assert ticket.shape[0]==253 and (np.bitwise_count(ticket)==6).all()
        u,v=np.triu_indices(10,1)
        high=np.max(np.bitwise_count(ticket[...,u]&ticket[...,v]),axis=-1)
        assert (high<=1).all() and (area[...,1]==113500).all() and (area[...,2]==2350).all()
        grade=np.bitwise_count(ticket&balls[1000:,None,None])
        bonus=(ticket&flags[1000:,6,None,None])!=0
        outcome=np.stack([c.sum(-1,dtype=int) for c in [grade==3,grade==4,(grade==5)&~bonus,(grade==5)&bonus,grade==6]],-1)
        assert np.array_equal(load(p)['counts'].reshape(253,748,5)[:,ids],outcome)
        num+=ticket.size
        arr.append(area);spans.append(np.bitwise_count(np.bitwise_or.reduce(ticket,-1)))
        if p%12==0:print(now(),p,num,flush=True)
    areas=np.stack(arr);use=np.stack(spans)
    with Path('results/areas.npz').open('xb') as f:np.savez_compressed(f,ids=ids,area=areas,usage=use)
    save('spans.json',dict(last=last,checked=num,details={name:dict(fair=areas[:,:,j].mean((0,1))/81450.6,used=use[:,:,j].mean()) for j,name in enumerate(names)}))
if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]))
