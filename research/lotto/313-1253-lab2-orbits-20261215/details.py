from spread import *
def detail(work):
    extra_names=['C-F52-6A','H-F52-6A','C-G52-3A','R7-F52-6A','R5-F52-6A','U-F52-6A']
    extra_wide=['R6-F52-6V','R7-F52-6V','C-F52-6V','H-G52-3V','R1-G52-3V','U-F52-5V']
    indexes=[cases.index(k) for k in extra_names]
    wide=[p+'-'+tag+'V' for p in P for tag in variants]
    more=[wide.index(n) for n in extra_wide]
    m=extra_names+extra_wide
    lock('details-lock.json',dict(target=m),['extra-range.cpp','details.py','spans.py','spread.json',work/'extra-range',work/'ranges'])
    existing=read('area-selection.json')['names']
    with np.load('criteria.npz') as f:groups=f['maps'][1000:];prob=f['prob']
    triplets=[('G',0),('F',1),('T',2),('W',3)]
    rule=['G52','F52','T260','W260']
    with np.load('results/spread.npz') as f:v=f['counts'][4128:].reshape(60,253,88,5)
    real=np.uint64(1)<<(db[1000:,1:7]-1).astype('u8')
    winning=real.sum(1)
    def index(t,g):
        lo=np.bitwise_count(t&g[:,0,None]).astype(int)
        hi=np.bitwise_count(t&g[:,1,None]).astype(int)
        return 7*lo-lo*(lo-1)//2+hi
    def conditional(tickets,label):
        typ=label.split('-')[1]
        key=next((j for j,(s,_) in enumerate(triplets) if typ.startswith(s)),None)
        if key is None:return np.zeros((253,4))
        z=groups[:,key]
        ticket=index(tickets,z);actual=index(winning[:,None],z)
        return prob[:,actual,ticket].sum(-1).T
    audit=[];use=[];area=[];conditional_sets=[]
    seen={}
    for p in range(13,73):
        tags=[f'{p}-{a}-{min(a+49,1253)}' for a in range(1001,1254,50)]
        subprocess.run([work/'extra-range',work,*map(str,indexes),*map(str,[-1-i for i in more])],input='\n'.join(tags)+'\n',text=True,check=True)
        subprocess.run([work/'ranges',work],input='\n'.join('detail-'+k for k in tags)+'\n',text=True,check=True)
        def combine(prefix,dtype,columns,n):
            return np.concatenate([np.fromfile(work/(prefix+key+'.bin'),dtype=dtype).reshape(-1,n,columns) for key in tags])
        current=combine('screen-detail-','<u8',10,len(m))
        other=combine('screen-','<u8',10,len(existing))
        ticket=np.concatenate([current,other],axis=1)
        vals=combine('span-detail-','<i4',3,len(m))
        assert (vals[:,:,1]==113500).all() and (vals[:,:,2]==2350).all()
        y=grade(current,np.arange(1001,1254))
        assert np.array_equal(y[:,:len(indexes)],load(p)['counts'].reshape(253,748,5)[:,indexes])
        assert np.array_equal(y[:,len(indexes):],v[p-13][:,more])
        use.append(np.bitwise_count(np.bitwise_or.reduce(current,-1)));area.append(vals)
        conditional_sets.append(np.stack([conditional(ticket[:,j],s) for j,s in enumerate(m+existing)],axis=1))
        if p%12==0:print(now(),p,flush=True)
    x=np.stack(conditional_sets);a=np.stack(area);u=np.stack(use)
    names=m+existing
    with Path('results/details.npz').open('xb') as f:np.savez_compressed(f,area=a,used=u,conditional=x,names=names)
    details=read('spans.json')['details']
    details.update({s:dict(fair=a[:,:,j].mean((0,1))/81450.6,used=u[:,:,j].mean()) for j,s in enumerate(m)})
    rows=[['방법','사용 번호 평균','이론 5등 이상%','이론 4등 이상%','이론 3등 이상%','그룹별 조건부 5등 이상 게임','그룹별 조건부 4등 이상 게임','그룹별 조건부 3등 이상 게임','그룹별 조건부 1등 게임']]
    for j,s in enumerate(names):
        d=details[s]
        if x[:,:,j].sum()>0:d['cond']=x[:,:,j].sum((0,1))
        rows.append([s,d['used'],*d['fair'],*d.get('cond',['']*4)])
    table('가능한-당첨범위',rows)
    save('coverage.json',details)
if __name__=='__main__':detail(Path(sys.argv[1]))
