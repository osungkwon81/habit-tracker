from score import *
from io import StringIO
def audit_series(pp):
    rows=[['시드','회차','원형','20게임','10게임','30게임']]
    for p in pp:
        x,v,g=inputs([p])
        with np.load(prev/f'runs/{p}.npz') as ref:f=ref['anchor']
        s=StringIO()
        for t in (0,49,50,99,100,149):
            print(p,t+1105,f[t],len(src),*x[0,t],file=s)
            for j in range(len(src)):print(*v[0,t,j],*g[0,t,j],file=s)
        lines=subprocess.check_output([str(prev/'audit')],input=s.getvalue(),text=True).splitlines()
        assert len(lines)==len(src)*6
        for line in lines:
            a,b,c,d,e,h=map(int,line.split(','))
            assert (e,h)==tuple(v[0,b-1105,c])
            rows.append([a,b,src[c],d,e,h])
    write('원형범위검산',rows)
def test(tag,prefix):
    x,z,g,pick=fetch(tag)
    full=read(out/(prefix+'요약.json'))
    seq=read(tag+'.json')['seq']
    for p in seq:
        ev=read(f'runs/{p}.json')
        for path,dig in ev['hashes'].items():
            if not path.endswith('.tmp'):assert sha(path)==dig
    # Check ranks independently using one lookup per selected ticket.
    a,v,tickets=inputs(seq)
    truths=np.loadtxt(cov/'draws.tsv',dtype=int)[1104:,1:]
    gr=grades(x,g)
    grade=np.zeros_like(gr)
    quick=np.array([0,0,0,1,2,3,5],int)
    for r,n in enumerate(truths):
        legal=[2**(int(i)-1) for i in n[:6]];b=2**(int(n[6])-1)
        game=np.concatenate((x[:,r].reshape(len(x),2,10),g[:,r]),axis=1)
        hit=sum((game&part!=0).astype('u1') for part in legal)
        result=quick[hit]+((game&b!=0)&(hit==5))
        for i in range(5):grade[:,r,:,i]=(result==i+1).sum(-1)
    assert (grade==gr).all()
    # Cross-check S1 without vectorized policy code.
    for p in range(len(seq)):
        last=None
        for r in range(150):
            options=v[p,r]
            eligible=[j for j in range(1,len(src)) if np.min(options[j]-options[2])>=0]
            if last is not None:
                rise=[j for j in eligible if min(options[j]-last)>0]
                steady=[j for j in eligible if min(options[j]-last)>=0]
                eligible=rise or steady or eligible
            j=max(eligible,key=lambda q:int(options[q,1]))
            assert j==pick[p,r,names.index('S1')]
            last=options[j]
    rows=[['시드','첫 회부터 연속 두 확률 상승 최대 회차수','첫 회부터 두 확률 무하락 최대 회차수','사후 동시상승 상한 횟수','S1직후 두 값 상승 불가능','R32직후 두 값 상승 불가능']]
    for i,p in enumerate(seq):
        cur=v[i,:,1:,:];long=np.zeros(len(src)-1,int)
        strict=weak=np.ones(len(src)-1,bool)
        length=length0=1
        for j in range(1,150):
            d=cur[j][None,:,:]-cur[j-1][:,None,:]
            rising=(d>0).all(2)
            strict=(strict[:,None]&rising).any(0)
            weak=(weak[:,None]&(d>=0).all(2)).any(0)
            length+=int(strict.any());length0+=int(weak.any())
            long=(long[:,None]+rising).max(0)
        impossible=[(~(cur[1:]>z[i,:-1,names.index(k),None,:]).all(2).any(1)).sum() for k in ['S1','R32']]
        rows.append([p,length,length0,int(long.max()),*impossible])
    write(prefix+'동시상승가능성',rows)
    print(tag,grade.shape,'verified',int(time.time()),flush=True)
if __name__=='__main__':
    for file in ['inputs.json','policy.json']:
        for p,h in read(file)['files'].items():assert sha(p)==h
    test('main','');test('extra','추가')
    audit_series([2101,2136,2171,3001,3010])
