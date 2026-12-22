from run import *
from statistics import NormalDist
import csv
def table(name,rows):
    with Path(name+'.csv').open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
def ci(x,k=1):
    n=x.shape[0]
    z=NormalDist().inv_cdf(1-.025/k)
    t=z+(z**3+z)/(4*(n-1))+(5*z**5+16*z**3+3*z)/(96*(n-1)**2)
    avg=x.mean(0);w=t*x.std(0,ddof=1)/np.sqrt(n)
    return np.stack((avg,avg-w,avg+w),axis=-1)
def aggregate(seq):
    n=388 if seq[-1]<=6 else 300 if seq[-1]<=12 else 253
    keys=labels+(['현행','7+3','C-무작위'] if seq[-1]<=72 else [])
    hit=np.zeros((n,len(keys)),dtype='i4');upper=np.zeros_like(hit)
    area=np.zeros(144,'i8');span=area.copy();tot=np.zeros((len(keys),5),'i8')
    top=[];seen=np.zeros_like(hit)
    for p in seq:
        x=load(p)
        g=x['grades'] if p>72 else np.concatenate((x['grades'],x['old']),axis=1)
        tot+=g.sum(0,dtype='i8')
        hit+=g.sum(-1)>0;upper+=g[...,1:].sum(-1,dtype=int)
        area+=x['area'].sum(0,dtype='i8');span+=x['span'].sum(0,dtype='i8')
        seen+=g[...,4]
        for j,k in zip(*np.where(g[...,4])):
            top.append([keys[k],p,(313 if n==388 else 701 if n==300 else 1001)+int(j)])
    assert np.array_equal(upper.sum(0),tot[:,1:].sum(1))
    trials=n*len(seq)
    result={}
    for j,k in enumerate(keys):
        result[k]=dict(draws=n,seeds=len(seq),n=trials,hits=hit[:,j].sum(),pct=hit[:,j].sum()*100/trials,grades=tot[j],upper=upper[:,j].sum(),games=tot[j].sum(),
            jackrounds=(seen[:,j]>0).sum(),fair=(area[j]/trials/81450.6 if j<144 else None),span=span[j]/trials if j<144 else None,vs={})
    for ref in (['현행','7+3'] if seq[-1]<=72 else [])+['R5-5V','R6-6A']:
        r=keys.index(ref)
        paired=hit-hit[:,r,None]
        delta=np.stack([paired*100,(upper-upper[:,r,None])*10],axis=-1)/len(seq)
        a=ci(delta);b=ci(delta,40)
        for j,k in enumerate(keys[:144]):
            result[k]['vs'][ref]=dict(hit=a[j,0],upper=a[j,1],adjusted=b[j] if k in fixed else None,wdl=[(np.sign(paired[:,j])==u).sum() for u in (1,0,-1)])
    return result,top
def write(part,aggregates):
    rows=[['구간','방식','회차 수','시드 수','묶음 수','당첨 묶음','적중률%','5등 이상 게임','4등 이상 게임','5등','4등','3등','2등','1등','1등 회차 수','공정 추첨 5등 이상%','사용 번호 수 평균']]
    paired=[['구간','고정 후보','기준','지표','차이 %p','95% 하한','95% 상한','보정 하한','보정 상한']]
    for t,z in aggregates.items():
        for name,v in z.items():
            rows.append([t,name,v['draws'],v['seeds'],v['n'],v['hits'],v['pct'],v['games'],v['upper'],*v['grades'],v['jackrounds'],v['fair'],v['span']])
            if name in fixed:
                for b,data in v['vs'].items():
                    for j,m in enumerate(('hit','upper')):paired.append([t,name,b,m,*data[m],*data['adjusted'][j,1:]])
    table(part+'-144',rows);table(part+'-고정차이',paired)
def run():
    z={};winners=[]
    for t,j,k in [('탐색',1,6),('선별',7,12),('비교',13,36),('추가',37,72),('합산',13,72)]:
        z[t],w=aggregate(range(j,k+1))
        if t!='합산':winners.extend(w)
    assert z['합산']['R5-5V']['hits']==3681 and z['합산']['R6-6A']['hits']==3792
    assert np.array_equal(z['합산']['현행']['grades'],[3401,207,4,0,0])
    save('original.json',z);write('기존시드',z)
    table('기존시드-1등',[['방식','시드','대상회차']]+winners)
    names=sorted(labels,key=lambda k:(-z['합산'][k]['hits'],-z['합산'][k]['upper']))
    print('가장 높은 적중률',[(k,z['합산'][k]['pct'],z['합산'][k]['upper']) for k in names[:4]])
    print('네 구간 현행 동시 상회',[i for i in labels if all(tab[i][j]>tab['현행'][j] for tab in z.values() for j in ['hits','upper'])])
    print('1등',winners[:10])
def fresh(last):
    z,tops=aggregate(range(73,last+1))
    save('extra.json',z);write('새시드',{'새시드':z})
    table('새시드-1등',[['방식','시드','대상회차']]+tops)
    for k in fixed+['R6-6A','R9-6A','R10-6A']:
        v=z[k];print(k,v['n'],round(v['pct'],3),v['grades'],v['upper'])
if __name__=='__main__':
    fixed=read('locked.json')['names']
    if len(sys.argv)==1:run()
    else:fresh(read('done.json')['last'])
