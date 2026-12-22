from rank import *
def collect(group,prefix0):
    def readcsv(name):
        with (result/(prefix0+name+'.csv')).open(encoding='utf-8-sig') as f:
            import csv
            return list(csv.reader(f))[1:]
    keys,h,r,proof=compiled('OABCDE',group)
    s,v,g=stages('E',group);n=len(s['seq'])
    seq=s['seq'];idx=np.arange(n)[:,None],np.arange(150)[None,:]
    seedstats={}
    for row in readcsv('단독당첨회차')+readcsv('보조후보단독'):
        seedstats[(row[0],int(row[1]))]=int(row[6])
    labels0=codes+['E-P7-02','E-P7-21','A-P8-14','E-P7-20','Z-K5-101','D-P7-14']
    check=[]
    for key in labels0:
        z=v[(*idx,h[:,:,keys.index(key)])]
        u=(np.diff(z,axis=1)>0).all(-1).sum(1)
        joint=np.array([seedstats[(key,p)] for p in seq])
        check.append([z,u,joint])
    rows=[];summary={}
    ref=check[3]
    for k,(z,u,joint) in zip(labels0,check):
        delta=u-ref[1];obs=joint-ref[2]
        trend=z.reshape(n,3,50,2).mean(2)
        good=(np.diff(trend,axis=1)>0).all((1,2))
        diff=((z-ref[0]).mean(1))*100/N
        positives=(diff>0).all(-1)
        count=lambda r:[int((r>0).sum()),int((r==0).sum()),int((r<0).sum())]
        summary[k]=dict(up=count(delta),hit=count(obs),trend=int(good.sum()),both=int(positives.sum()),min=int(delta.min()),max=int(delta.max()))
        for i,p in enumerate(seq):
            rows.append([k,p,*diff[i],delta[i],obs[i],int(good[i]),*list(np.round(trend[i].ravel()*100/N,7))])
    save(result/(prefix0+'시드점검.json'),summary)
    write(prefix0+'시드점검',[['방식','시드','L72대비자체%p','L72대비합산%p','동시상승횟수차','합산적중수차','세구간동시증가','초기자체','초기합산','중기자체','중기합산','최근자체','최근합산']]+rows)
    print(group,{k:summary[k] for k in ['E-P7-02','E-P7-21','A-P8-14']})
    return summary
if __name__=='__main__':
    a=collect('main','');b=collect('extra','추가')
    notes=['','## L72와 같은 시드끼리 비교','',
       '아래 값은 L72 대비 증가·같음·감소한 시드 수다. 서로 다른 추첨 회차 수로 해석할 수 없다. 150회 전체의 합산 적중 수와 직전 회차 대비 두 확률 동시 상승 횟수를 구분했다.','',
       '| 후보 | 71개 동시 상승 | 71개 합산 적중 | 추가 10개 동시 상승 | 추가 10개 합산 적중 |','| --- | ---: | ---: | ---: | ---: |']
    for k in ['E-P7-02','E-P7-21','A-P8-14','E-P7-20','D-P7-14']:
        notes+=['| '+k+' | '+' | '.join(' / '.join(map(str,t[k][i])) for t in [a,b] for i in ['up','hit'])+' |']
    notes+=['','[주 시드별 차이](시드점검.csv) · [추가 시드별 차이](추가시드점검.csv)']
    with (result/'결과.md').open('a') as f:f.write('\n'.join(notes)+'\n')
