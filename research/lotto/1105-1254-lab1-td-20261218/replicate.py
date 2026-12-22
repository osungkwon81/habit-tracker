from finalists import *
def wins(v,anchor):
    return min(v['delta'])>1e-12 and v['rise']>anchor[0] and v['fall']<anchor[1]
def run(p):
    steps=[slopes(i) for i in (0,1)];qty=[k*149 for k in [71,10]]
    candidates=[];a0=[];match=[];selected=set()
    for t in alltags:
        q=getsel(t,0)[1];add=getsel(t,1)[1]
        if 10<=q['sd']<=60:
            for key,a in q['unique'].items():
                if not wins(a,steps[0]):continue
                col=a['j']
                b=add['unique'][add['alias'][col]]
                candidates.append(key);selected.add(origin(t))
                a0.append([key,origin(t),q['sd'],a['avg'][0],a['avg'][1],*a['delta'],a['rise']*100/qty[0],a['fall']*100/qty[0],*b['avg'],*b['delta'],b['rise']*100/qty[1],b['fall']*100/qty[1],wins(b,steps[1])])
    assert len(candidates)==p['counts']['riseFall']
    table('동반개선재현성',['설정 원본 이론편차 자체% 합산% 자체개선%p 합산개선%p 동반상승% 동반하락% 추가자체% 추가합산% 추가자체개선%p 추가합산개선%p 추가동반상승% 추가동반하락% 추가동시충족'.split()]+a0)
    dig=[]
    for i in range(2):
        s,g=games(i,baseline+candidates);n=len(s)
        tr=old.truth();mask=tr[:,0]
        h=np.bitwise_count(g['g']&mask[None,:,None,None]).max(-1)>=3
        f=np.bitwise_count(s['anchor']&mask[None,:,None]).max(-1)>=3
        solo=h&~f[:,:,None];u=h|f[:,:,None]
        r=[];seen=set()
        for j,k in enumerate(baseline+candidates):
            z=g[:,:,j]
            sig=hashlib.sha256(np.sort(z['g'],axis=2).tobytes()).hexdigest()
            if j>=4:seen.add(sig)
            row=[k]
            for span in (50,100,150):
                row.extend([h[:,-span:,j].mean()*100,solo[:,-span:,j].sum()/n,u[:,-span:,j].mean()*100])
            r.append(row)
        table(['','추가'][i]+'동반개선실적',['설정 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산%'.split()]+r)
        dig.append(dict(unique=len(seen),observedAboveP=[sum(row[j]>r[2][j] for row in r[4:]) for j in range(1,10)],observedAbovePD=[sum(row[j]>max(r[2][j],r[3][j]) for row in r[4:]) for j in range(1,10)]))
    print(len(candidates),sum(a[-1] for a in a0),dig,flush=True)
    save(out/'재현성.json',dict(plan=sha(out/'후보확정.json'),when=time.time(),count=len(candidates),replicated=sum(a[-1] for a in a0),actual=dig))
if __name__=='__main__':run(freezeplan())
