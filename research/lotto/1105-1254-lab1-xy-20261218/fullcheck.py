from results import *
import io
def verify(plan,part):
    keys=base+list(dict.fromkeys(plan['chosen'][s] for s in ['main','safe','consistent','rising']))
    s,v=cards(keys,part);seeds=groups[part]
    selected=[2112,2118,2124,2130,2136,2142,2148,2154,2160,2166] if not part else [3003,3006,3009]
    def one(seed):
        t0=time.time();j=seeds.index(seed);text=io.StringIO();wanted=[];names=[]
        for t in range(150):
            unique={}
            for m,key in enumerate(keys):
                a=v[j,t,m]
                hand=tuple(sorted(a['g'].tolist()));count=a['v'].tolist()
                if hand in unique:assert unique[hand][0]==count;unique[hand][1].append(key)
                else:unique[hand]=(count,[key])
            val=int(s['fixed'][j,t]);print(seed,t+1105,val,len(unique),*s['anchor'][j,t],file=text)
            for e,(g,(cnt,labels)) in enumerate(unique.items()):
                print(*cnt,*g,file=text);wanted.append([seed,t+1105,e,val,*cnt]);names.append(' '.join(labels))
        data=subprocess.check_output([str(orig/'audit')],input=text.getvalue(),text=True)
        actual=[list(map(int,z.split(','))) for z in data.splitlines()]
        assert actual==wanted
        f=Path('proof')/'direct'/f'{seed}.csv'
        with f.open('x',encoding='utf-8-sig',newline='') as fp:
            wr=csv.writer(fp);wr.writerow('시드 회차 순번 고정20 자체 합산 설정'.split())
            for record,ids in zip(actual,names):wr.writerow([*record,ids])
        print(seed,len(actual),round(time.time()-t0,1),int(time.time()),flush=True)
        return dict(seed=seed,records=len(actual),sha=sha(f))
    with ThreadPoolExecutor(max_workers=2) as w:outcome=list(w.map(one,selected))
    return dict(seedList=selected,labels=keys,rows=outcome,records=sum(r['records'] for r in outcome),source=sha(orig/'audit.cpp'),binary=sha(orig/'audit'))
if __name__=='__main__':
    Path('proof/direct').mkdir()
    p=getplan()
    save(out/'직접검산.json',dict(main=verify(p,0),extra=verify(p,1)))
