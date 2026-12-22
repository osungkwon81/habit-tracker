from matrix import *
def run():
    setup=getphase(6).team['setup']
    prev={(r['stage'],r['generation']):r for x in range(1,5) for r in read(stagefile(x))['records']}
    out=[]
    for k in range(1,6):
        b=Bank(k);g=setup(b)
        fixed=aggregate(b.ref[:,:,:3])
        for v in [3,4,5]:
            cards=g[:,:,v]
            h=levels(cards,b.win).max(-1)
            raw=aggregate(h)
            delta,loo=margins(raw[:,None],fixed)
            rec=dict(stage=v,name=selected(v)[1]['label'],generation=k,n=b.n,totals=raw.sum(0),base=fixed.sum(0),delta=delta[0],min=loo[0],digest=fingerprint(h),winner=fingerprint(cards))
            if (v,k) in prev:
                assert prev[v,k]['winner']==rec['winner'] and np.array_equal(prev[v,k]['min'],rec['min'])
            else:out.append(rec)
            if v==k:assert read(path(k)/'재생성검산.json')['replay']==rec['winner']
        if k==5:out.extend(compare(v,b) for v in [1,2])
    assert len(out)==9
    save(stagefile(5),dict(when=time.time(),engine=sha('matrix.py'),reused=sha('reuse.py'),records=out))
    print('ok',stamp())
if __name__=='__main__':run()
