from screen import HERE,write_json
import json, numpy as np
q=json.loads((HERE/'field-summary.json').read_text())
assert q['empirical']==133
g=np.concatenate([np.load(HERE/f'fresh{n}-field.npz')['grades'] for n in [1,2,3]])
h=(g>0).any(axis=-1).astype(int)
results={}
for k in [0,5,32,37,96,101,128,133]:
    win=(g[:,:,k,:]>0).sum(axis=-1)
    results[k]=dict(hits=int(h[:,:,k].sum()),games=int(win.sum()),extraWins=int((win-h[:,:,k]).sum()),
            distribution=np.bincount(win.flatten()).tolist(),hitPct=float(100*h[:,:,k].mean()),
            split=[int(h[:,a:b,k].sum()) for a,b in [(0,100),(100,200),(200,253)]])
contrast={}
for diff,base in [(5,[0,32,96,128]),(32,[0,5,96,101]),(96,[0,5,32,37])]:
    contrast[diff]=[int((h[:,:,k+diff]-h[:,:,k]).sum()) for k in base]
pairs=[(k,k+5) for k in range(0,384,8)]
effects=[int((h[:,:,b]-h[:,:,a]).sum()) for a,b in pairs]
stats=dict(up=int(sum(x>0 for x in effects)),down=int(sum(x<0 for x in effects)),ties=int(sum(x==0 for x in effects)),
           median=float(np.median(effects)),mean=float(np.mean(effects)),min=min(effects),max=max(effects))
write_json('factors.json',dict(details=results,contrast=contrast,start5vsGreedy=stats))
print([(i,r['hits'],r['games'],r['distribution']) for i,r in results.items()],contrast,stats)
