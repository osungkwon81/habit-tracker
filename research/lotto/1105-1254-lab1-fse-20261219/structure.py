from performance import *
def run():
    lock=locked()
    assert sha(wsdir/'check')==prev['check']
    assert sha(wsdir/'결과/계산확률.json')==prev['결과/계산확률.json']
    names=refs+[lock['winner']]
    b=panel(0,True)
    with np.load(out/'고정게임.npz') as src:card=src['deck'][:71,:,4+lock['index']]
    def one(i):
        t=np.dtype([('n','i4'),('prior','i4'),('anchor','u8',20),('test','u8',10)])
        x=np.empty(150,t)
        x['n']=1;x['prior']=b.other[i];x['anchor']=b.fixed[i];x['test']=card[i]
        raw=subprocess.check_output([str(wsdir/'check')],input=x.tobytes())
        return np.frombuffer(raw,'i4').reshape(150,2)
    with ThreadPoolExecutor(max_workers=5) as workers:
        z=np.stack(list(workers.map(one,range(71))))
    prior=read(wsdir/'결과/계산확률.json')['raw']
    by={v[0]:v[1:] for v in prior}
    series=[(0,100),(100,150),(0,150)]
    by[names[-1]]=np.concatenate([z[:,a:b].mean((0,1))*100/ws.N for a,b in series]).tolist()
    vals=[[name,*by[name]] for name in names]
    write(out/'추첨전확률.csv','방식 앞100자체 앞100합산 뒤50자체 뒤50합산 전체자체 전체합산',vals)
    save(out/'구조.json',dict(when=time.time(),raw=vals,count=71*150,result=eng.fingerprint(z),source=sha('structure.py'),test=sha(wsdir/'check')))
    print('area',by[names[-1]],stamp(),flush=True)
if __name__=='__main__':run()
