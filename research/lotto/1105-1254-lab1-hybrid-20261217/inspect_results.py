from supplement import *
from io import StringIO
import csv
def meta(p,fn):
    src=json.loads(Path(fn).read_text())
    for key,value in src['files'].items():
        if not key.endswith('.tmp'):assert sha(key)==value,(p,key)
def draw_masks(g):
    return [{i+1 for i in range(45) if int(x)>>i&1} for x in g]
def verify_grades(g,results):
    out=np.zeros_like(results)
    for i,r in enumerate(draws[1104:]):
        wins=set(r[1:7]);b=int(r[-1])
        for j,t in enumerate(g[i]):
            for v in t:
                x=int(v);n=sum(1 for k in wins if x&(1<<(int(k)-1)))
                if n>=3:
                    rank=0 if n==3 else 1 if n==4 else 4 if n==6 else 3 if x&(1<<(b-1)) else 2
                    out[i,j,rank]+=1
    assert np.array_equal(out,results)
def check(p):
    for k in ('runs','secondary'):meta(p,f'{k}/{p}.json')
    a=load(p);b=secondary(p)
    g=np.concatenate([a['games'],b['games']],1)
    x=fixed(p)[:,3:23]
    with np.load(f'runs/{p}.npz') as u,np.load(f'secondary/{p}.npz') as v:
        grades=np.concatenate([u['grade'],v['grade']],1)
        anchors=u['anchor']
    vv=np.concatenate([a['wins'],b['wins']],1)
    verify_grades(np.concatenate([x.reshape(150,2,10),g],axis=1),grades)
    if p in [2101,2136,2171,3001,3010]:
        s=StringIO()
        for i in [0,49,50,99,100,149]:
            print(p,1105+i,anchors[i],44,*x[i],file=s)
            for j in range(44):
                print(*vv[i,j],*g[i,j],file=s)
        rows=subprocess.check_output(['./audit'],input=s.getvalue(),text=True).strip().splitlines()
        assert len(rows)==44*6
        return [[c,d,allnames[int(j)],f,u,v] for c,d,j,f,u,v in [r.split(',') for r in rows]]
    return []
if __name__=='__main__':
    for file in ['inputs.json','secondary/inputs.json']:meta(0,file)
    with open('결과/정확확률검산.csv','x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['시드','회차','방식','고정20장','자체10장','합산30장'])
        for p in [*range(2101,2172),*range(3001,3011)]:
            while not Path(f'secondary/{p}.json').exists() and time.time()<1797513610:time.sleep(2)
            rows=check(p)
            w.writerows(rows);f.flush()
            print(p,150*46*10,len(rows),int(time.time()),flush=True)
