from results import *
ext=Path('연장')
models=base+['N-S910','N-T010','N-P018','N-S802']
menu='NOPQRST'
def extended(tag,rows):
    with (ext/(tag+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
def initial(i):
    p=read(ext/'입력.json')
    for f,h in p['proof'].items():assert sha(f)==h,f
    seq=groups[i]
    for k in seq:assert sha('state/'+str(k)+'.ext')==p['frozen'][str(k)]
    return np.stack([np.fromfile('state/'+str(u)+'.ext',typ).reshape(150,len(models)) for u in seq])
def keep():
    ext.mkdir();(ext/'policy').mkdir()
    p=getplan()
    assert models[4:]==[p['chosen'][k] for k in ['main','safe','consistent','rising']]
    proof={str(x):sha(x) for x in ['연장계획.md','extra_plan.py',out/'후보확정.json',out/'검토.json',out/'요약.json',out/'추가요약.json',out/'핵심비교.csv',out/'전체설정.csv',out/'추가전체설정.csv',out/'교체기록.json',out/'상승제약.json','등록.json']}
    entries={}
    for i in [0,1]:
        s,z=cards(models,i)
        for j,k in enumerate(groups[i]):
            name='state/'+str(k)+'.ext'
            with open(name,'xb') as f:z[j].tofile(f)
            entries[str(k)]=sha(name)
        assert np.all(z['v'][:,:,4:]>=z['v'][:,:,1,None])
        assert np.all(z['v'][:,:,5:7]>=z['v'][:,:,3,None])
        a=z['v'][:,:,4];diff=np.diff(a,axis=1)
        print(i,len(z),int((diff>0).all(-1).sum()),int((diff<0).all(-1).sum()),time.time())
    save(ext/'입력.json',dict(proof=proof,frozen=entries,models=models,started=1797596616,extraAsked=1797598049,end=1797599616,when=time.time(),selected=p['chosen']))
if __name__=='__main__':keep()
