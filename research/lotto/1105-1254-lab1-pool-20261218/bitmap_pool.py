from rank_pool import *
import io
from concurrent.futures import ThreadPoolExecutor
def verify(part,plan,folder):
    q=plan['selected']
    labels0=list(dict.fromkeys(ref+[q[z] for z in ['main','own_guarded','high','up','single']]))
    src0,items,lut,_=combined(part)
    h=selected_h(part,lut,labels0)
    idx=(np.arange(len(src0))[:,None,None],np.arange(150)[None,:,None],h)
    g=items['g'][idx];v=items['v'][idx]
    s=dict(x=src0['anchor'],seq=groups[int(part=='extra')],fixed=src0['fixed'])
    del items
    h=np.broadcast_to(np.arange(len(labels0)),h.shape)
    wanted=range(len(labels0))
    src=orig/'audit'
    def check(i):
        t0=time.time()
        p=int(s['seq'][i]);buf=io.StringIO()
        expected=[];labels_seen=[]
        for t in range(150):
            existing={}
            for j,k in zip(wanted,labels0):
                pick=h[i,t,j]
                code=tuple(sorted(g[i,t,pick].tolist()))
                counts=v[i,t,pick].tolist()
                if code in existing:
                    assert existing[code][0]==counts
                    existing[code][1].append(k)
                else:existing[code]=(counts,[k])
            anchor=int(s['fixed'][i,t])
            print(p,t+1105,anchor,len(existing),*s['x'][i,t],file=buf)
            for j,(code,(areas,ids)) in enumerate(existing.items()):
                print(*areas,*code,file=buf)
                expected.append([p,t+1105,j,anchor,*areas])
                labels_seen.append(' '.join(ids))
        result0=subprocess.check_output([str(src)],input=buf.getvalue(),text=True)
        checked=[list(map(int,z.split(','))) for z in result0.splitlines()]
        assert expected==checked
        dest=folder/f'{p}.csv'
        with dest.open('x',encoding='utf-8-sig') as f:
            print('시드,회차,순서,고정20장,자체,합산,설정',file=f)
            for q,a in zip(checked,labels_seen):print(*q,a,sep=',',file=f)
        print('verified',p,len(checked),round(time.time()-t0,3),int(time.time()),flush=True)
        return dict(p=p,checks=len(checked),sha=sha(dest))
    with ThreadPoolExecutor(max_workers=2) as pool:
        checks=list(pool.map(check,(range(0,71,5) if part=='main' else [0,3,6,9])))
    save(folder/(part+'.json'),dict(methods=labels0,checked=checks,count=sum(q['checks'] for q in checks),file=sha(src),program=sha(orig/'audit.cpp'),time=time.time()))
if __name__=='__main__':
    while not (result/'선발확정.json').exists():
        if time.time()>1797596000:raise TimeoutError()
        time.sleep(4)
    folder=Path('결과/직접확인');folder.mkdir()
    plan=read('결과/선발확정.json')
    for part in ['main','extra']:verify(part,plan,folder)
