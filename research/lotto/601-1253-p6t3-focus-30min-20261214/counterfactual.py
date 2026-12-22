from deliver import *
def exact():
    table=[['구간','선택','적중률%','예상 또는 실제 적중 수','5등','4등','3등','2등','1등','260개 중 균등과 차이%p','95하한','95상한','보정하한','보정상한']]
    ext=np.load(HERE/'extended-var.npz')
    for section,tags in list(GROUPS.items())[:2]:
        x=load_group(tags,True,[5,11,15])
        k=24 if tags==PRIMARY else 8
        raw=ext['raw'][:24] if k==24 else ext['raw'][24:]
        raw=raw[:,:,2].reshape(-1,5)
        sub=x['sub']
        assert np.all(raw>=sub)
        def p(g,n):
            t=g.sum(-1).astype(float)
            prob=1-np.prod(1-t[:,None]/(n-np.arange(10)),axis=1)
            for i in range(0,len(t),117):
                assert abs(prob[i]-(1-math.comb(n-int(t[i]),10)/math.comb(n,10)))<1e-12
            return prob
        h=np.column_stack((p(raw,12000),p(sub,260),x['hit'].astype(float)))
        y=h.reshape(k,253,5).mean(0)*100
        y-=y[:,1:2].copy()
        b=np.empty((400000,5),'f4')
        rng=np.random.default_rng(141222)
        for v in range(0,len(b),1000):
            ii=rng.integers(0,253,(1000,253))+np.arange(1000)[:,None]*253
            w=np.bincount(ii.ravel(),minlength=253000).reshape(1000,253)
            b[v:v+1000]=w@y/253
        for j,method in enumerate(['원본 12000개 균등','후보 260개 균등','M021','Q','가중치 1500·3장']):
            g=raw.sum(0)/1200 if j==0 else sub.sum(0)/26 if j==1 else num(x['grades'][:,j-2]).sum(0)
            ci=np.quantile(b[:,j],[.025,.975,.025/1000,1-.025/1000])
            vals=np.round([h[:,j].mean()*100,h[:,j].sum(),*g,y[:,j].mean(),*ci],6)
            table.append([section,method,*vals])
            print(section,method,vals[[0,7,8,9]])
    rows_csv('같은후보무작위',table)
if __name__=='__main__':exact()
