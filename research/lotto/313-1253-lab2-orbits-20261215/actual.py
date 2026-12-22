from distribution import *
def main(work):
    lock('actual-lock.json',dict(panels=[13,72]),['actual.cpp','actual.py',work/'actual','experiment.json'])
    def compute(p):
        s=subprocess.check_output([work/'actual',work,str(p)],text=True)
        x=np.loadtxt(s.splitlines())
        assert x.shape==(253,10) and (x[:,0]==p).all() and (x[:,1]==np.arange(1001,1254)).all()
        if p==13:
            ref=exact('C')
            assert x[0,2]==ref[2]['covered'] and np.max(np.abs(x[0,3:6]-[k['sd'] for k in ref]))<1e-8
        return x
    first=compute(13)
    print(now(),13,first[0].tolist(),flush=True)
    group=[first]
    with ThreadPoolExecutor(3) as pool:
        for i,z in enumerate(pool.map(compute,range(14,73)),14):
            group.append(z)
            if i%6==0:print(now(),i,flush=True)
    f=np.concatenate(group);rows=[]
    stats={}
    for k,j in (('C',2),('H',6)):
        u=f[:,j]/81450.6
        stats[k]=dict(coverage=u.mean(),min=u.min(),max=u.max(),sd=np.sqrt(np.mean(f[:,j+1:j+4]**2,0)),quantile=np.quantile(u,[.1,.5,.9]))
    table('현행과-혼합-전체범위',[['시드','회차','현행 3등 이상 조합 수','현행 5등 이상 표준편차','현행 4등 이상 표준편차','현행 3등 이상 표준편차','혼합 3등 이상 조합 수','혼합 5등 이상 표준편차','혼합 4등 이상 표준편차','혼합 3등 이상 표준편차']]+f.tolist())
    save('actual.json',stats)
if __name__=='__main__':main(Path(sys.argv[1]))
