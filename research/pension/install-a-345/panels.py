from input import *
from collections import Counter,defaultdict
def dist(counter):
    n=sum(counter.values());assert n
    def cut(frac):
        level=0
        for i in sorted(counter):
            level+=counter[i]
            if level>=frac*n:return i
    return dict(n=n,lo=cut(.025),mid=cut(.5),hi=cut(.975),
                avg=round(sum(x*y for x,y in counter.items())/n,5),nonzero=n-counter[0])
def snapshot(final):
    timing=Path('walk-progress.csv').read_text().splitlines()
    last=int(timing[-1].split(',')[1])
    assert last%9==0
    hist=defaultdict(lambda:[Counter() for i in range(24)])
    with open('sensitivity.csv') as f:
        next(f)
        for i in range(last):
            seed,w,l,*values=map(int,next(f).split(','))
            assert seed==20261218345001+10000019*(i//9)
            assert (w,l)==((64,256,512)[(i%9)//3],(0,63,126)[i%3]) and len(values)==24
            if i==3:
                result=read('core.json')['stats']['walk']
                assert values==sum((result[k][t]['cum'] for t in ('all','later') for k in ('2','4')),[])
            for offset in (0,6,12,18):
                z=values[offset:offset+6]
                assert z==sorted(z,reverse=True)
            buckets=hist[f'{w}-{l}']
            for cell,v in zip(buckets,values):cell[v]+=1
        if final:assert f.read()==''
    total=[sum((s[j] for s in hist.values()),Counter()) for j in range(24)]
    value=dict(through=int(timing[-1].split(',')[0]),n=last,finish=final,
               groups={k:[dist(c) for c in arr] for k,arr in hist.items()},total=[dist(c) for c in total])
    assert all(x['n']==last for x in value['total'])
    print(last,'panels',last//9,'seeds')
    for i in (0,6,12,18):print([x['avg'] for x in value['total'][i:i+6]])
    print('4set 7+ and 6+ averages',[(k,round(v[6]['avg'],2),round(v[7]['avg'],2)) for k,v in value['groups'].items()])
    return value
if __name__=='__main__':
    import sys
    final=sys.argv[1]=='final'
    save('panels.json' if final else 'review1-panels.json',snapshot(final))
