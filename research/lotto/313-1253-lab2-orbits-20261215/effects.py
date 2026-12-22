from distribution import *
def compare():
    v=read('observed.json')['합산']['models']
    tags=[k for j,k in enumerate(cases) if j%68>=4]
    stamp=Path('chance.log').read_text().splitlines()[-1].split()
    assert stamp[1]=='complete'
    sims=np.loadtxt('chance.csv',delimiter=',',skiprows=1)
    assert len(sims)==int(stamp[2]) and np.array_equal(sims[:,0],np.arange(len(sims)))
    checks={}
    for i,key in enumerate(('hits','upper','score')):
        chosen=max(tags,key=lambda k:v[k][key])
        gap=(v[chosen][key]-v['현행'][key])*(15180 if key=='score' else 1)
        sim=sims[:,3+i]
        checks[key]=dict(name=chosen,gap=gap,n=int((sim>=gap-1e-8).sum()),pct=(sim>=gap-1e-8).mean()*100,quantiles=np.quantile(sim,[.025,.5,.975]))
    result=dict(simulations=len(sims),end=int(stamp[0]),tests=checks)
    print(len(sims),[(k,d['name'],round(d['pct'],2)) for k,d in checks.items()])
    save('multitest.json',result)
if __name__=='__main__':compare()
