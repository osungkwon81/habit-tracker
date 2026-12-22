from screen import HERE,WORK,write_json
from metrics import merge
import subprocess,numpy as np
exhausted={}
for label,tags in [('fresh',['fresh1','fresh2','fresh3']),('stress',['stress1'])]:
    d=merge(tags)
    leader=np.load(HERE/'leader.npz')
    checks=[]
    for id in [0,32,128,133,387,388]:
        if id==133 and label=='fresh':
            arr=leader['games']
            exact=leader['covered']
        else:
            j=d['methods'].tolist().index(id)
            arr=d['games'][:,:,j]
            exact=d['covered'][:,:,j]
        for i in range(len(d['panels'])):
            r=0 if i%2==0 else -1
            checks.append((d['rounds'][r],arr[i,r],exact[i,r]))
    payload=''.join(str(r)+' '+' '.join(map(str,g))+'\n' for r,g,z in checks)
    cfg=subprocess.run([WORK/'cover'],input=payload,capture_output=True,text=True,check=True)
    assert list(map(int,cfg.stdout.split()))==[int(z) for r,g,z in checks]
    exhausted[label]=len(checks)
    print(label,'exhaustive numerators matched',len(checks),flush=True)
write_json('coverage-check.json',exhausted)
