from kernel import *
from refinement import refine
def teams(b,options):
    initial=[i for i,x in enumerate(options) if len(x)==8]
    polish=[i for i,x in enumerate(options) if len(x)==12]
    result=[None]*len(options)
    for run,indices in ((combo,initial),(refine,polish)):
        if not indices:continue
        g=run(b,[options[i] for i in indices])
        for ix,pos in enumerate(indices):result[pos]=g[:,:,ix]
    return np.stack(result,2)
def features(b,cards):
    grades=rank(cards,b.win)
    h=grades.max(3)
    prior=shift(h)
    hit=(h>0).astype('i4');upper=(h>=2).astype('i4')
    link=hit*(prior>0);up=((prior>0)&(h>prior)).astype('i4')
    parent=b.ref[:,:,1:3].max(2)
    separate=hit*(parent[:,:,None]==0)
    extra=upper*(parent[:,:,None]<=1)
    near=(np.bitwise_count(cards&b.win[None,:,0,None,None])==2).sum(3)
    return [3*hit+6*link+4*upper,hit+6*upper+4*up,2*separate+5*extra+2*link,near+3*hit+7*upper,5*upper-2*hit-link,hit+separate+4*up+3*extra]
def logic(b):
    v=b.ref[:,:,1:3].max(2)
    last=shift(v)
    return {20:(last==0)&(np.arange(b.length)>0),21:last>=1,22:roll(v>0,4)>=2,23:shift(b.ref[:,:,1])>shift(b.ref[:,:,2]),24:shift(b.ref[:,:,2])>shift(b.ref[:,:,1])}
def competition(b,d,which):
    cards=teams(b,d['options'])
    features0=features(b,cards)
    mem={};a=[None]*len(d['hands'])
    for i in needed(d,which):
        group,window,mode,risk=d['hands'][i]
        slots=np.array(d['groups'][group])
        if (window,mode) not in mem:mem[window,mode]=roll(features0[mode],window)
        scores=mem[window,mode][:,:,slots].copy()
        scores[:,:,0]+=risk
        select=slots[np.argmax(scores,2)]
        a[i]=take(cards,select)
    return a,logic(b)
def nominated(end):
    result=[]
    for j in range(1,end+1):
        d,r=chosen(j)
        result.extend([d['hands'][k] for k in r['rule'][1:3]])
    return result
def provenance():
    return ['refine','refine.cpp','refinement.py','adaptive.py']+[f'part{j}/대표.json' for j in range(1,7)]
