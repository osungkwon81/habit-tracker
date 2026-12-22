from extra_score import *
import io
def confirm(plan,part):
    keys=base+models[4:6]+[plan['goals']['main'],plan['goals']['nGuard']]
    s,z=getnew(finalists(plan),part)
    idx=[finalists(plan).index(k) for k in keys]
    seeds=groups[part]
    def one(seed):
        start=time.time();pos=seeds.index(seed)
        rows=io.StringIO();expected=[];labels=[]
        for t in range(150):
            actions={}
            for k,a in zip(keys,idx):
                g=z[pos,t,a]
                hand=tuple(sorted(g['g'].tolist()))
                v=g['v'].tolist()
                if hand in actions:
                    assert actions[hand][0]==v
                    actions[hand][1].append(k)
                else:actions[hand]=(v,[k])
            fixed=int(s['fixed'][pos,t]);print(seed,t+1105,fixed,len(actions),*s['anchor'][pos,t],file=rows)
            for i,(cards0,(scores,names0)) in enumerate(actions.items()):
                print(*scores,*cards0,file=rows)
                expected.append([seed,t+1105,i,fixed,*scores]);labels.append(' '.join(names0))
        text=subprocess.check_output([str(orig/'audit')],input=rows.getvalue(),text=True)
        seen=[list(map(int,q.split(','))) for q in text.splitlines()]
        assert seen==expected
        f=ext/'전수확률'/f'{seed}.csv'
        with f.open('x',encoding='utf-8-sig',newline='') as fp:
            w=csv.writer(fp);w.writerow('시드 회차 순번 고정20 자체 합산 방식'.split())
            for a,b in zip(seen,labels):w.writerow([*a,b])
        print(seed,len(seen),round(time.time()-start,1),int(time.time()),flush=True)
        return dict(seed=seed,rows=len(seen),sha=sha(f))
    with ThreadPoolExecutor(max_workers=4) as workers:checked=list(workers.map(one,seeds))
    save(ext/'전수확률'/f'{part}.json',dict(time=time.time(),labels=keys,total=sum(a['rows'] for a in checked),cases=len(keys)*150*len(seeds),members=checked,source=sha(orig/'audit.cpp'),program=sha(orig/'audit')))
if __name__=='__main__':
    p=waitExt();(ext/'전수확률').mkdir()
    for i in [0,1]:confirm(p,i)
