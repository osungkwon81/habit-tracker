from confirm import *
def check(tags,part):
    tick=time.monotonic();games=[];locations=defaultdict(list)
    for t,p in pairs(tags):
        f=HERE/f'score-{t}-{p}.npz'
        while not f.exists() or not zipfile.is_zipfile(f):
            if time.monotonic()-tick>900:raise TimeoutError(t)
            time.sleep(2)
        v=np.load(f)
        g=np.memmap(work(t,p).with_suffix('.bank'),'<u8',mode='r').reshape(253,12000)
        picks=v['ids'][:,2:410]
        selected=g[np.arange(253)[:,None,None],picks]
        assert np.array_equal(results(selected,v['rounds']),v['grades'][:,2:410])
        for i,j,s in zip(*np.where(v['grades'][:,2:410]==1)):
            r=int(v['rounds'][i]);balls=set(DRAWS[r-1,1:7].tolist())
            mask=int(selected[i,j,s])
            assert balls==set(k+1 for k in range(45) if (mask>>k)&1)
            q=np.memmap(work(t,p).with_suffix('.idx'),schema,mode='r').reshape(253,504)
            assert g[i,q[i,j+2]['ids'][q[i,j+2]['k'][s]]]==mask
            locations[r].append([part,p,r,names[j+2],1+int(q[i,j+2]['k'][s]),s+1])
        games.append(selected)
    lots=np.stack(games)
    ledger=[];events=[]
    for i,r in enumerate(range(1001,1254)):
        u=np.unique(lots[:,i,:].reshape(-1))
        win=int(np.bitwise_or.reduce(np.left_shift(np.uint64(1),DRAWS[r-1,1:7].astype('u8')-1)))
        assert (win in u)==bool(locations[r])
        ledger.append([r,len(u),len(u)/D,len(locations[r])])
        events.extend(locations[r])
    rows(part+'-회차별조합수',[['추첨회차','408종의 최종 고유 조합 수','공정추첨 1등 조건부 확률','최종 1등 횟수'],*ledger])
    rows(part+'-최종1등확인',[['구간','시드','회차','방식','후보 내 위치','최종 순서'],*events])
    print(part,len(events),sum(int(r[-1]>0) for r in ledger),sum(r[1] for r in ledger)/253,sum(r[2] for r in ledger),now(),flush=True)
if __name__=='__main__':
    check(PRIMARY,'기본')
    check(EXTRA,'추가')
