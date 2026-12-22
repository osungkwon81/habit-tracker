from protocol import *
from report import table
D=8145060
rows=np.loadtxt('distinct.csv',skiprows=1,delimiter=',',dtype=int)
assert np.array_equal(rows[:,0],np.arange(1001,1254))
null=np.loadtxt('uniform-trials.csv',skiprows=1,delimiter=',',dtype=int)
assert len(null)%64==0 and np.array_equal(null[:,0],np.arange(len(null)))
assert (null[:,2]>=null[:,1]).all() and np.all((0<=null[:,3])&(null[:,3]<2560))
report=obj('summary.json')['비교+반복']
best=case(obj('special-lock.json')['special']['Q'])
maximum=report[best]['hits']; difference=maximum-report[case(0)]['hits']
observed=report[case(0)]['n']
assert observed==253*40
def stat(v,threshold):
    return dict(n=len(v),threshold=threshold,meet=int((v>=threshold).sum()),rate=float((v>=threshold).mean()),average=float(v.mean()),q=np.quantile(v,[.025,.5,.975]).tolist())
def jackpot(col):
    q=rows[:,col]/D
    return dict(mean_distinct=float(rows[:,col].mean()),expect=float(q.sum()),p_ge1=float(1-np.prod(1-q)))
summary=dict(utc=utc(),trials=len(null),choice=best,top=stat(null[:,2],maximum),advantage=stat(null[:,2]-null[:,1],difference),
    base=stat(null[:,1],report[case(0)]['hits']),all_methods=jackpot(1),installed=jackpot(2))
save('null-summary.json',summary)
print(json.dumps(summary,ensure_ascii=False))
