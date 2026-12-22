from finalists import *
import tempfile
def test():
    q=freezeplan()
    tags=list(dict.fromkeys(q['goals'][k][0] for k in ('main','trend','both')))
    rows=[];n=0
    # Rotate later inputs without modifying the source or past rows, then check every prefix decision.
    with tempfile.TemporaryDirectory(dir='selection') as name:
        for t in tags:
            x,_=combined(origin(t),0);actual,_=getsel(t,0)
            exe,book=('ledger','reserve') if t in names else ('pair','book')
            for cut in (50,100):
                w=x['v'].copy()
                w[:,cut:]=w[:,cut:][:,::-1].copy()
                assert np.array_equal(w[:,:cut],x['v'][:,:cut])
                fn=Path(name)/f'{t}.{cut}.bin'
                inp=np.asarray([len(w),w.shape[2]],'i4').tobytes()+w.tobytes()
                subprocess.run(['./'+exe,'selection/'+book+'.txt',str(fn)],input=inp,check=True)
                sim=np.fromfile(fn,'u1').reshape(actual.shape)
                assert np.array_equal(actual[:,:cut],sim[:,:cut])
                diff=(actual[:,cut:]!=sim[:,cut:]).sum();assert diff>0
                total=actual[:,:cut].size
                n+=total
                rows.append(dict(group=t,endRound=1104+cut,checked=total,earlierChanges=0,laterChanges=diff,earlierSignature=hashlib.sha256(sim[:,:cut].tobytes()).hexdigest()))
                print(t,cut,total,int(time.time()),flush=True)
    save(out/'시간순검증.json',dict(time=time.time(),tags=tags,rows=rows,checks=n,source=sha('prefixcheck.py'),plan=sha(out/'후보확정.json')))
if __name__=='__main__':test()
