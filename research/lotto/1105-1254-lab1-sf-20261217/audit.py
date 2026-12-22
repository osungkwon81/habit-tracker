from score import *
from io import StringIO
def check(tag,prefix,verify):
    meta,x,z,g,sel=fetch(tag);seq=meta['seq']
    g0=np.concatenate([x.reshape(len(seq),150,2,10),g],axis=2)
    results=grade(g0)
    numbers=np.loadtxt(cov/'draws.tsv',dtype=int)[1104:]
    for t,n in enumerate(numbers):
        six=[1<<(int(k)-1) for k in n[1:7]];extra=1<<(int(n[7])-1)
        tickets=g0[:,t]
        hit=sum(((tickets&b)>0).astype('u1') for b in six)
        ranks=np.array([0,0,0,1,2,3,5])[hit]+((hit==5)&(tickets&extra!=0))
        assert (np.stack([(ranks==q).sum(-1) for q in range(1,6)],-1)==results[:,t]).all()
    selected=read(root/'요약.json')['best']['choose']
    idx=names.index(selected)
    before,v,forms=inputs(seq)
    for a,p in enumerate(seq):
        prior=None
        for r in range(150):
            values=v[a,r];i=sel[a,r,idx]
            assert (values[i]>=values[2]).all()
            assert np.array_equal(g[a,r,idx],forms[a,r,i])
            assert np.all(z[a,r,idx]==values[i])
            prior=values[i]
    for p in verify:
        i=seq.index(p)
        with np.load(orig/f'runs/{p}.npz') as ref:anc=ref['anchor']
        s=StringIO()
        for j in [0,49,50,99,100,149]:
            print(p,j+1105,anc[j],len(pool),*x[i,j],file=s)
            for a in range(len(pool)):print(*v[i,j,a],*forms[i,j,a],file=s)
        check=subprocess.check_output([str(orig/'audit')],input=s.getvalue(),text=True).splitlines()
        assert len(check)==len(pool)*6
        for line in check:
            p,r,b,f,s,c=map(int,line.split(','))
            assert (s,c)==tuple(v[i,r-1105,b])
            refs.append([p,r,pool[b],f,s,c])
    paths=[['시드','시작부터 매회 동시 상승 가능 회차 수','시작부터 무하락 가능 회차 수','미래 정보를 안다고 가정한 동시 상승 횟수 상한','직전 주 후보에서 상승 불가능한 전환 수']]
    for a,p in enumerate(seq):
        vals=v[a,:,1:]
        strict=steady=np.ones(15,bool);count=np.zeros(15,int);slen=tlen=1
        for j in range(1,150):
            delta=vals[j][None,:,:]-vals[j-1][:,None,:]
            up=(delta>0).all(2)
            strict=(strict[:,None]&up).any(0);steady=(steady[:,None]&(delta>=0).all(2)).any(0)
            slen+=int(strict.any());tlen+=int(steady.any())
            count=(count[:,None]+up).max(0)
        paths.append([p,slen,tlen,int(count.max()),int((~(vals[1:]>z[a,:-1,idx,None,:]).all(-1).any(-1)).sum())])
    write(prefix+'연속상승가능성',paths)
    print(tag,results.shape,selected,int(time.time()),flush=True)
if __name__=='__main__':
    for n in ['manifest','selection']:
        for p,h in read(n+'.json')['files'].items():assert sha(p)==h
    refs=[['시드','회차','원형','고정20장 범위','자체10장 범위','합산30장 범위']]
    for tag,prefix,s in [('main','',[2101,2118,2136,2154,2171]),('extra','추가',[3001,3010])]:
        while not (root/(prefix+'요약.json')).exists() and time.time()<1797515410:time.sleep(1)
        check(tag,prefix,s)
    write('정확확률검산',refs)
