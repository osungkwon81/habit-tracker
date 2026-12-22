from resume import main,changes
from zpick import *
def totals(t,i):
 m=read(f'sel/{t}{i}.diag')
 ix,stats=get(t,i)
 a=load(t,i)['options']['g']
 u=np.ascontiguousarray(np.sort(a,axis=-1)).view('V80').reshape(-1,96)
 mask=(u!=u[:,0:1]);mask[:,0]=True
 # Use an exact dictionary per set of seed and draw for the compact identifiers.
 codes=np.zeros(u.shape,'u2')
 for j in range(len(u)):
    lookup=ids[j]
    for h in np.flatnonzero(mask[j]):
        val=u[j,h].tobytes()
        codes[j,h]=lookup.setdefault(val,len(lookup))
    codes[j,~mask[j]]=codes[j,0]
 vv=ix.reshape(len(u),-1)-7
 pick=np.take_along_axis(codes,vv,axis=1)
 if t=='Z':reference[i]=pick
 ar=np.fromfile(f'sel/{t}{i}.reach','u1').reshape(-1,96)
 visits=np.take_along_axis(ar,vv,axis=1)
 assert sha(f'sel/{t}{i}.reach')==m['proof']
 signatures=[hashlib.sha256(z.tobytes()).hexdigest() for z in pick.T]
 save(f'sel/{t}{i}.compare',dict(when=time.time(),sig=signatures,used=visits.sum(0),rows=(visits>0).sum(0),diff=(pick!=reference[i]).sum(0),same=(pick==reference[i]).all(1).sum()))
 print(t,i,len(set(signatures)),int((pick!=reference[i]).any(1).sum()),int(time.time()),flush=True)
if __name__=='__main__':
 labels=main+list(changes);reference={};byi={i:[{} for _ in range(150*len(groups[i]))] for i in [0,1]}
 while True:
    pending=[(t,i) for t in labels for i in [0,1] if Path(f'sel/{t}{i}.diag').exists() and not Path(f'sel/{t}{i}.compare').exists()]
    if pending:
        for t,i in pending:
            ids=byi[i];totals(t,i)
    elif all(Path(f'sel/{t}1.compare').exists() for t in labels):break
    elif time.time()>end-70:raise TimeoutError('trace')
    else:time.sleep(2)
 save('선택지수.json',dict(when=time.time(),order=labels,count=[[len(row) for row in byi[i]] for i in [0,1]]))
