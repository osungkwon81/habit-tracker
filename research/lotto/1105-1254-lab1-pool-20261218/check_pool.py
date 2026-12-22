from selection_pool import *
def check(pack,workers):
    path=Path('audit')/pack;path.mkdir(parents=True,exist_ok=False)
    stats={}
    for t in pack:
        while not Path('runs/'+t+'/main.json').exists():
            if time.time()>1797596020:raise TimeoutError(t)
            time.sleep(5)
        stats[t]=read(f'runs/{t}/plan.json')['width']
    def one(p):
        st=time.time()
        f=path/f'{p}.dat'
        ids=[t+str(w) for t,w in stats.items()]
        cnt=int(subprocess.check_output(['./rescore',str(p),str(f)]+ids))
        assert f.stat().st_size==150*sum(stats.values())*5
        if p%10==1:print(pack,p,cnt,round(time.time()-st,2),int(time.time()),flush=True)
        return [p,sha(f),cnt]
    for part,seq in zip(['main','extra'],groups):
        for t in pack:
            while not Path('runs/'+t+'/'+part+'.json').exists():
                if time.time()>1797596020:raise TimeoutError(t)
                time.sleep(4)
        with ThreadPoolExecutor(max_workers=workers) as w:data=list(w.map(one,seq))
        save(path/(part+'.json'),dict(pack=pack,widths=stats,results=data,time=time.time(),source=sha('rescore.cpp'),program=sha('rescore')))
        print(pack,part,sum(x[-1] for x in data),time.time(),flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:
        tag,num=s.split('/')
        check(tag,int(num))
