from metrics import *
from prepare import orig
import io,subprocess
s=io.StringIO()
for key in ['main','extra']:
 seq,x,v,g,keep=inputs(key)
 for i in [0,len(seq)//2,len(seq)-1]:
  p=seq[i]
  with np.load(orig/f'runs/{p}.npz') as f:fixed=f['anchor']
  for r in [0,49,50,99,100,149]:
   print(p,r+1105,fixed[r].item(),6,*x[i,r].flat,file=s)
   for j in range(21,27):print(*v[i,r,j],*g[i,r,j],file=s)
rows=subprocess.check_output([str(orig/'audit')],input=s.getvalue(),text=True).splitlines()
assert len(rows)==216
write('직접검산',[['시드','회차','후보','고정','자체','합산']]+[[u,w,modes[int(j)],q,a,b] for u,w,j,q,a,b in [z.split(',') for z in rows]])
print(len(rows),time.time())
