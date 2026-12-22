from performance import *
def run():
    l=locked()
    assert sha(wsdir/'check')==prev['check']
    b=panel(0,True)
    pos=[i for i in range(4) if i!=l['index']]
    with np.load(out/'고정게임.npz') as fp:cards=fp['deck'][:71,:,[i+4 for i in pos]]
    def area(i):
        pieces=np.empty(150,dtype=[('n','i4'),('ref','i4'),('fixed','u8',20),('cards','u8',(3,10))])
        pieces['n']=3;pieces['ref']=b.other[i];pieces['fixed']=b.fixed[i];pieces['cards']=cards[i]
        raw=subprocess.check_output([str(wsdir/'check')],input=pieces.tobytes())
        if i%10==0:print(i,stamp(),flush=True)
        return np.frombuffer(raw,'i4').reshape(150,3,2)
    with ThreadPoolExecutor(max_workers=5) as pool:y=np.stack(list(pool.map(area,range(71))))
    val=read(out/'구조.json')['raw']
    added=[]
    for col,i in enumerate(pos):
        a=np.concatenate([y[:,a:t,col].mean((0,1))*100/ws.N for a,t in [(0,100),(100,150),(0,150)]])
        added.append([l['labels'][i],*a])
    write(out/'모든대표확률.csv','방식 앞100자체 앞100합산 뒤50자체 뒤50합산 전체자체 전체합산',val+added)
    save(out/'추가조합확률.json',dict(when=time.time(),sets=3*71*150,added=added,source=sha('otherareas.py'),digest=eng.fingerprint(y)))
    print(added,flush=True)
if __name__=='__main__':run()
