from metrics import *
from prepare import orig
import io,subprocess
s=io.StringIO()
ks=base+['S72','B72','L72','L73']
meta,x,v,g,sel=fetch('main')
for i in [0,70]:
 p=meta['seq'][i]
 with np.load(orig/f'runs/{p}.npz') as f:fixed=f['anchor']
 for r in range(150):
  print(p,r+1105,fixed[r].item(),len(ks),*x[i,r].flat,file=s)
  for k in ks:
   j=names.index(k)
   print(*v[i,r,j],*g[i,r,j],file=s)
rows=subprocess.check_output([str(orig/'audit')],input=s.getvalue(),text=True).splitlines()
assert len(rows)==2400
write('최종검산',[['시드','회차','후보','고정','자체','합산']]+[[u,w,ks[int(j)],q,a,b] for u,w,j,q,a,b in [z.split(',') for z in rows]])
print(len(rows),time.time())
