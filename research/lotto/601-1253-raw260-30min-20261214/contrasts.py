from extcalc import *
from report import saveCsv
import math
# Descriptive post-selection intervals, by draw. No fresh-draw interpretation.
l=[];raw=[];base=[];parent=[]
for p in P:
    with np.load(HERE/f'panel{p}.npz') as new,np.load(HERE/f'ref{p}.npz') as current:
        l.append((new['grades'][:,:,1]>0).any(-1));raw.append(new['raw'].sum(-1))
        base.append((current['grades'][:,:3]>0).any(-1));parent.append(current['raw'])
raw=np.concatenate(raw).astype(float)
base=np.concatenate(base).astype(float)
l=np.concatenate(l).astype(float)
parent=np.concatenate(parent).astype(float)
d=[];info=[]
for c in [35,51,153,63]:
    i=ALL.index(c)
    info.append([name(c)+' + M021','현행','원본 개수'])
    d.append(raw[:,c//10]-parent)
    for k,title in enumerate(['현행','기존 M021','기존 Z1']):
        info.append([name(c)+' + M021',title,'최종 %p'])
        d.append(100*(l[:,i]-base[:,k]))
arr=np.stack([v.reshape(24,253).mean(0) for v in d],1)
rng=np.random.default_rng(2026121404)
result=[]
for _ in range(400):
    idx=rng.integers(0,253,(1000,253))
    w=np.bincount((np.arange(1000)[:,None]*253+idx).ravel(),minlength=253000).reshape(1000,253)
    result.append(w@arr/253)
bands=np.quantile(np.concatenate(result),[.025,.975,.025/400,1-.025/400],axis=0).T
out=[['설정','기준','단위','평균차','95하한','95상한','400개보정하한','400개보정상한']]
for j,row in enumerate(info):
    out.append(row+list(np.round([arr[:,j].mean(),*bands[j]],6)))
saveCsv('사후비교',out)
for row in out[1:7]:print(*row)
