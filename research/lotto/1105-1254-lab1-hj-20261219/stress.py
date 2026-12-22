from kernel import *
def stress(stage):
    p=ws.path(stage);d,r=chosen(stage)
    a,b=[eng.load_train(p,t) for t in ['기본','변경']]
    possible=(np.minimum(a['loo'],b['loo'])[:,:,:2]>0).all((1,2))
    left=np.flatnonzero(possible).tolist()
    assert len(left)==r['pass2']
    rows=[];trace=[]
    for k in range(1,stage):
        if not left:break
        bank=panel(k)
        _,h=eng.replay(bank,program(stage),d,left)
        x=eng.aggregate(h)
        delta,lower=eng.margins(x,eng.aggregate(bank.ref[:,:,:3]))
        prev=len(left)
        for i,id0 in enumerate(left):rows.append([d['rules'][id0][0],k,*x[:,i].sum(0),*lower[i].min(0)])
        left=[id0 for v,id0 in zip(lower,left) if (v[:,:2]>0).all()]
        trace.append([k,prev,len(left)])
    write(p/'추가교차.csv',['후보','원본',*metric,*['최저'+s for s in metric]],rows)
    save(p/'추가교차.json',dict(when=time.time(),source=sha('stress.py'),passed=r['pass2'],stages=trace,survivors=left,labels=[d['rules'][n][0] for n in left]))
    print('all earlier',stage,trace,len(left),stamp(),flush=True)
if __name__=='__main__':stress(int(sys.argv[1]))
