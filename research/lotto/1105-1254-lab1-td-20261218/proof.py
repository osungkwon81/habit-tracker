from finalists import *
import io
def tested(p):
    return list(dict.fromkeys(p['goals'][w] for w in ['main','trend','safest','closest','both','guardP','guardD','guardX','bestStep'] if w in p['goals']))[:6]
def verify(p,i):
    tags=tested(p)
    keys=baseline+tags
    s,x=games(i,keys);seq=groups[i];paths=out/'전수대조'
    prior=prev/'연장/전수확률';previous=read(prior/f'{i}.json')
    def check1(k):
        seed=seq[k];t0=time.time()
        f=prior/f'{seed}.csv'
        assert sha(f)==previous['members'][k]['sha']
        stamped={}
        with f.open(encoding='utf-8-sig') as rows:
            for row in list(csv.reader(rows))[1:]:
                draw=int(row[1])-1105
                for name in row[6].split():
                    if name in baseline:stamped[draw,name]=list(map(int,row[3:6]))
        assert len(stamped)==600
        buf=io.StringIO();expected=[];labels=[]
        for j in range(150):
            h=int(s['fixed'][k,j])
            cache={};known={}
            for n,key in enumerate(keys):
                y=x[k,j,n]
                combo=tuple(sorted(y['g'].tolist()))
                assert len(set(combo+tuple(s['anchor'][k,j].tolist())))==30
                assert all(m.bit_count()==6 and m<1<<45 for m in combo)
                score=y['v'].tolist()
                if n<4:
                    assert stamped[j,key]==[h,*score]
                    known[combo]=score
                if n>=4:
                    if combo in known:assert known[combo]==score
                    c=cache.setdefault(combo,[score,[]]);assert c[0]==score;c[1].append(key)
            print(seed,1105+j,h,len(cache),*s['anchor'][k,j],file=buf)
            for a,(hand,(v,nm)) in enumerate(cache.items()):
                print(*v,*hand,file=buf);labels.append(' '.join(nm));expected.append([seed,j+1105,a,h,*v])
        direct=subprocess.check_output([str(orig/'audit')],input=buf.getvalue(),text=True)
        rows=[list(map(int,z.split(','))) for z in direct.splitlines()]
        assert rows==expected
        f=paths/f'{seed}.csv'
        with f.open('x',encoding='utf-8-sig',newline='') as fp:
            w=csv.writer(fp);w.writerow('시드 회차 순서 고정20 자체 합산 후보'.split())
            for a,b in zip(rows,labels):w.writerow([*a,b])
        print(seed,len(rows),round(time.time()-t0,1),int(time.time()),flush=True)
        return dict(seed=seed,count=len(rows),sha=sha(f))
    with ThreadPoolExecutor(max_workers=4) as ex:results=list(ex.map(check1,range(len(seq))))
    save(paths/f'{i}.json',dict(time=time.time(),tags=tags,checked=len(seq)*150*len(tags),cases=sum(q['count'] for q in results),matched=len(seq)*600,results=results,source=sha(orig/'audit.cpp'),program=sha(orig/'audit'),original=sha(prior/f'{i}.json')))
if __name__=='__main__':
    p=freezeplan()
    (out/'전수대조').mkdir()
    for i in (0,1):
        while not all(sel(t,i).with_suffix('.json').exists() for t in alltags):
            if time.time()>end-140:raise TimeoutError('audit')
            time.sleep(5)
        verify(p,i)
