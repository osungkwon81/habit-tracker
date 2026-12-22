from hz_pick import *
def sweep(i,p):
    pre=['','추가'][i];n=len(groups[i])
    s,r=source(i);truth=old.truth()[:,0];fixed=np.bitwise_count(s['anchor']&truth[None,:,None]).max(-1)>=3
    count={};lines=[];table0=[];checks=0
    up,down=p['anchor'];ref=r['v'][:,:,6];a=np.diff(ref,axis=1)
    up=(a.min(-1)>0).sum();down=(a.max(-1)<0).sum()
    winners=[]
    score=read(out/(pre+'요약.json'))['details']
    for t in tags:
        ix,z=get(t,i)
        v=load(t,i)['options']
        hits=np.bitwise_count(v['g']&truth[None,:,None,None]).max(-1)>=3
        canonical=np.sort(v['g'],axis=3)
        cnt=len(count);memo={}
        for j,code in enumerate(params()):
            key=t+'-'+code
            alt=z['aliases'][j]
            if alt not in memo:
                m=z['metrics'][alt]
                idx=np.arange(n)[:,None],np.arange(150)[None,:],ix[:,:,j]-7
                sig=hashlib.sha256(canonical[idx].tobytes()).digest()
                alias=count.setdefault(sig,key)
                sel=v['v'][idx]
                assert np.allclose(sel.mean((0,1))*100/N,m['avg'],rtol=0,atol=1e-10)
                q=np.diff(sel.reshape(n,3,50,2).mean((0,2)),axis=0)
                assert bool((q>0).all())==m['both']
                own=hits[idx];b=own&~fixed;c=own|fixed
                history=[val for span in (50,100,150) for val in [own[:,-span:].mean()*100,b[:,-span:].sum()/n,c[:,-span:].mean()*100]]
                both=min(m['delta'])>0 and m['rise']>up and m['fall']<down
                memo[alt]=[alias,*m['avg'],*m['delta'],m['rise'],m['fall'],both,*np.array(m['period']).T.ravel(),m['both'],*history]
            line=[key,t,*memo[alt]]
            if line[9]:winners.append(key)
            if key in score:
                y=score[key]['bins'];checks+=1
                assert np.allclose(line[-9:],[y[b][m] for b,_,_ in bands[:3] for m in ['own','solo','joint']],atol=1e-10,rtol=0)
            lines.append(line)
        table0.append([t,len(z['aliases']),len(memo),len(count)-cnt,z['sd']])
        print(i,t,table0[-1],int(time.time()),flush=True)
    assert len(lines)==p['counts']['trials'] and checks==len(p['keys'])
    header='방식 원본 같은최종선발 자체% 합산% 자체차%p 합산차%p 동반상승 동반하락 네조건충족 초기자체 중기자체 최근자체 초기합산 중기합산 최근합산 연속동반상승 50자체 50단독 50합산 100자체 100단독 100합산 150자체 150단독 150합산'.split()
    assert all(len(row)==len(header) for row in lines)
    table(pre+'전체설정',[header]+lines)
    table(pre+'원본별건수',['원본 전체설정 원본내선발수 처음나온선발수 이론표준편차'.split()]+table0)
    return dict(unique=len(count),total=len(lines),steady=sum(int(q[16]) for q in lines),passed=winners,sha=sha(out/(pre+'전체설정.csv')))
if __name__=='__main__':
    p=plan();v=[sweep(i,p) for i in range(2)]
    save(out/'전수집계.json',dict(time=time.time(),records=v,matched=sorted(set(v[0]['passed'])&set(v[1]['passed'])),source=sha('hz_grid.py')))
