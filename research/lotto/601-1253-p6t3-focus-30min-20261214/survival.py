from deliver import *
def derive():
    stages=[['구간','단계','묶음 수','한 장 이상 적중','당첨률%','5등','4등','3등','2등','1등','후보 260에 당첨이 있던 묶음 중 적중%']]
    rare=[['구간','시드','회차','단계','등수','본번호 일치 수','보너스 일치']]
    for section,tags in list(GROUPS.items())[:2]:
        acc=defaultdict(list)
        for tag in tags:
            pp=EXT[tag][0]
            src=np.load(HERE/(tag+'-guard.npz'))
            for p in range(pp,pp+4):
                start=time.monotonic()
                path=WORK/f'{tag}-{p}.ext'
                while not path.exists() or path.stat().st_size!=253*3*96008:
                    if time.monotonic()-start>210:raise TimeoutError(tag)
                    time.sleep(1)
                r=np.arange(1001,1254);sl=slice((p-pp)*253,(p-pp+1)*253)
                raw=np.memmap(path,dtype=[('g','<u8',12000),('v','<f8')],mode='r').reshape(-1,3)[:,2]['g']
                x=np.memmap(WORK/f'{tag}-{p}.raw',dtype=FMT,mode='r').reshape(-1,6)[:,0]
                ix=x['options']['blocks'][:,0]
                subset=raw.reshape(-1,1200,10)[np.arange(253)[:,None],ix].reshape(-1,260)
                steps={'G6':raw,'T3':subset}
                for j in (5,11,15):
                    games=src['games'][sl,j]
                    assert np.all((subset[:,:,None]==games[:,None,:]).sum(1)==1)
                    steps[labels[j]]=games
                for name,games in steps.items():
                    vals=results(games,r)
                    acc[name].append(num(vals))
                    for i,j in zip(*np.where((vals==1)|(vals==2)|((vals==3)&(games.shape[1]==10)))):
                        nums=set(o+1 for o in range(45) if (int(games[i,j])>>o)&1)
                        obs=DRAWS[r[i]-1]
                        assert len(nums)==6 and obs[0]==r[i]
                        match=len(nums.intersection(obs[1:7]))
                        special=int(obs[7] in nums)
                        assert vals[i,j]==(1 if match==6 else 2 if special else 3) and match>=5
                        rare.append([section,p,r[i],name,vals[i,j],match,special])
            print(tag,'stage audit',time.strftime('%H:%M:%S'),flush=True)
        a={k:np.concatenate(v) for k,v in acc.items()}
        assert np.all(a['G6']>=a['T3'])
        valid=(a['T3'].sum(-1)>0).sum()
        for name,m in a.items():
            if name not in ['T3','G6']:assert np.all(m<=a['T3'])
            h=m.sum(-1)>0
            row=[section,name,len(m),int(h.sum()),h.mean()*100,*m.sum(0).tolist(),h.sum()*100/valid if name not in ('T3','G6') else '']
            print(row)
            stages.append(row)
    rows_csv('생존단계',stages)
    rows_csv('고등수재확인',rare)
if __name__=='__main__':derive()
