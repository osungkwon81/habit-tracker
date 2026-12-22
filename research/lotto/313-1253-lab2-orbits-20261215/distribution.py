from study import *
import csv
def table(name,rows):
    with Path(name+'.csv').open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
def exact(name):
    k,x,f=np.loadtxt('hist-'+name+'.tsv',dtype=int,skiprows=1).T
    rows=[]
    for t in [3,4,5]:
        val=x[k==t];n=f[k==t]
        assert n.sum()==8145060
        mean=n@val/n.sum()
        q=val[np.searchsorted(np.cumsum(n),np.ceil(n.sum()*np.array([.01,.1,.5,.9,.99])).astype(int))]
        sd=np.sqrt(n@((val-mean)**2)/n.sum())
        rows.append(dict(min=val.min(),max=val.max(),mean=mean,sd=sd,q=q,prob=(n[val>0].sum()/81450.6),covered=n[val>0].sum(),atleast400=n[val>=400].sum()/81450.6))
    return rows
def make():
    names=P[:-1]+['R8']
    z={n:exact(n) for n in names}
    assert z['R8'][2]['covered']==int(Path('rare.log').read_text().splitlines()[-1].split()[2])
    rows=[['원본','기준','최솟값','하위1%','하위10%','중앙값','상위10%','상위1%','최댓값','평균','표준편차','1게임 이상 회차 조합 수','1게임 이상 확률%','400게임 이상 확률%']]
    for k,v in z.items():
        for j,g in enumerate(v):
            rows.append([k,f'{5-j}등 이상',g['min'],*g['q'],g['max'],g['mean'],g['sd'],g['covered'],g['prob'],g['atleast400']])
        print(k,[round(float(a['sd']),3) for a in v],v[0]['min'],v[0]['max'],round(v[-1]['prob'],4))
    table('원본-전수',rows);save('distribution.json',z)
if __name__=='__main__':make()
