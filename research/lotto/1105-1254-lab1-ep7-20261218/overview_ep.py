from join_ep import *
import csv
import score_ep
def both_up(v):
    return (np.diff(v,axis=1)>0).all(-1)
def table():
    recap=[];traces=[];solo=[];unc=[];checks=[];rollup=[];dedup=[]
    names=extended()
    print(names,time.time(),flush=True)
    cols=['초기50','중간50','최근50']
    comparisons=10*(sum(read(result/(s+'선발.json'))['counts']['total'] for s in ['보조','직결'])+read(result/'선발확정.json')['counts']['total'])
    assert comparisons==133460
    def f(a):return [float(x) for x in np.ravel(a)]
    for part in ['main','extra']:
        title='기본' if part=='main' else '추가'
        pre='' if part=='main' else '추가'
        keys=focus()
        d=data3(part);n=len(groups[int(part=='extra')])
        assert len(d)==13346+5
        allsolo={}
        for p in ['','보조','직결']:
            for key,seedmap in read(result/(p+pre+'단독.json')).items():
                if key in allsolo:assert seedmap==allsolo[key]
                allsolo[key]=seedmap
        seq=groups[int(part=='extra')]
        s,v,g=arrays('W',part);tr=gettruth()
        fixed=(np.bitwise_count(s['x']&tr[None,:,0,None])>=3).any(-1)
        z=s['fixed']*100/N
        ref=np.diff(s['fixed'],axis=1)>0
        up_fixed=ref.sum()
        indicator=seq[0]
        ix=(np.arange(n)[:,None,None],np.arange(150)[None,:,None],extract3(part,names))
        own=(np.bitwise_count(g[ix]&tr[None,:,0,None,None])>=3).any(-1)
        union=own|fixed[:,:,None]
        basev=v[ix]
        p=basev*100/N
        del ix
        byseed=both_up(basev).sum(1)
        avg=basev.mean(1)*100/N
        dif=(basev-basev[:,:,4:5])
        lower=(dif<0).any(-1)
        print(part,'fixed',fixed.sum(),fixed.mean()*100,z.mean(),z.reshape(n,3,50).mean((0,2)),up_fixed,time.time(),flush=True)
        for j,k in enumerate(names):
            r=d[k];b=r['bins']
            assert byseed[:,j].sum()==r['up']
            assert np.allclose(avg[:,j].mean(0),r['mean'],atol=1e-9,rtol=0)
            assert own[:,:,j].sum()==b['최근150']['h']
            assert union[:,:,j].sum()==b['최근150']['j']
            assert lower[:,:,j].sum()+r['safe']==n*150
            if j>=5:
                assert not (dif[:,:,j].cumsum(1)<0).any()
                assert r['minimum']>=7
            for i,u in enumerate(seq):
                a=allsolo[k][str(u)]
                assert a==(np.where(own[i,:,j]&~fixed[i])[0]+1105).tolist()
                solo.append([title,k,u,*[sum(t>=1255-w for t in a) for w in [50,100,150]],' '.join(map(str,a))])
            groups0=np.array([b[q]['prob'] for q in cols])
            assert np.allclose(groups0,p[:,:,j].reshape(n,3,50,2).mean((0,2)),rtol=0,atol=1e-9)
            for t in range(150):
                traces.append([title,k,t+1105,*p[:,t,j].mean(0),z[:,t].mean(),n,own[:,t,j].sum(),(own[:,t,j]&~fixed[:,t]).sum(),union[:,t,j].sum()])
            vals=[title,k,*r['mean'],r['up'],(n*149),r['when'],r['down'],r['big'],r['carry'],r['possible'],r['peak'],r['k'],r['minimum'],r['u'],r['safe'],r['better'],r['same'],*groups0.T.ravel()]
            for w in (50,100,150):
                bb=b['최근'+str(w)]
                vals+=[bb['p'],bb['solo'],bb['jp'],bb['h'],bb['b'],bb['j'],bb['m']]
            recap.append(vals+b['최근150']['grades'])
            for idx,refname in enumerate(base):
                for field,series in [('자체',own),('합산',union)]:
                    pair=(series[:,:,j].astype(int)-series[:,:,idx]).mean(0)*100
                    out=ci(pair,comparisons)
                    assert np.allclose(out[:3],r['ci'][refname+field][:3],atol=1e-9)
                    unc.append([title,k,refname,field,150,*out])
            a=byseed[:,j]-byseed[:,4]
            eps=avg[:,j]-avg[:,4]
            hold=(eps>=-1e-10).all(-1)
            inc=(p[:,:,j].reshape(n,3,50,2).mean(2)[:,1:]>p[:,:,j].reshape(n,3,50,2).mean(2)[:,:2]).all((1,2))
            c=union[:,:,j].sum(1)-union[:,:,4].sum(1)
            just=own[:,:,j].sum(1)-own[:,:,4].sum(1)
            def wins(a):return [int((a>0).sum()),int((a==0).sum()),int((a<0).sum())]
            checks.append([title,k,n,hold.sum(),inc.sum(),*wins(a),*wins(just),*wins(c),int(((byseed[:,j]>byseed[:,3])&hold).sum()),(dif[:,:,j]<0).all(-1).sum(),
                           *np.sum(dif[:,:,j]<0,axis=(0,1)),*dif[:,:,j].min((0,1))*100/N])
        rollup.append([title,n,n*150,int(fixed.sum()),int((~fixed).sum()),fixed.mean()*100,z.mean(),*z.reshape(n,3,50).mean((0,2)),up_fixed])
        uniq=score_ep.paths(g)
        del g,v
        first={};rows=[]
        for fn in [lambda part:compiled('OXW',part),load_more,fuse_ep.load_more]:
            ks,h,records,proof=fn(part)
            for j in range(5,len(ks),75):
                use=ks[j:j+75]
                out=uniq[np.arange(n)[:,None,None],np.arange(150)[None,:,None],h[:,:,j:j+75]]
                for key,x in zip(use,np.moveaxis(out,-1,0)):
                    dig=hashlib.sha256(x.tobytes()).hexdigest()
                    first.setdefault(dig,key)
                    rows.append([title,key,dig,first[dig],records[key]['eligible']])
            del h
        assert len(rows)==13346
        ok=set(r[2] for r in rows if r[4])
        print(part,'dedup',len(first),len(ok),time.time(),flush=True)
        dedup+=rows
        rollup[-1]+=[len(first),len(ok)]
    header='시드구분 방식 자체계산% 합산계산% 동시상승 회차전환 동시상승률% 동시하락 0.01%p동시상승 다음회에도유지 유지판정대상 최장연속상승 E21평균보존 E21최소보존 E02평균보존 E21두지표이상 E21두지표초과 E21동일선택 전기자체% 중기자체% 최근자체% 전기합산% 중기합산% 최근합산%'.split()
    for w in [50,100,150]:
        header+=[str(w)+'회'+t for t in '자체적중률% 단독평균회 합산적중률% 자체총적중 단독총적중 합산총적중 고정20장실패'.split()]
    header+=[str(t)+'등' for t in [5,4,3,2,1]]
    for name,head,items in [
        ('핵심비교',header,recap),
        ('핵심회차별','시드구분 방식 회차 자체계산% 합산계산% 고정20장계산% 시드수 자체적중 단독적중 합산적중'.split(),traces),
        ('단독회차통합','시드구분 방식 시드 최근50회 최근100회 최근150회 단독당첨회차'.split(),solo),
        ('회차별차이구간','시드구분 방식 대비 유형 회차수 적중률차%p 95%하한 95%상한 보정133460하한 보정133460상한'.split(),unc),
        ('시드별안정성','시드구분 방식 시드수 두확률평균E21이상 세구간연속상승 동시상승승 동시상승무 동시상승패 자체적중승 자체적중무 자체적중패 합산적중승 합산적중무 합산적중패 두확률E21이상및동시상승E02초과 양쪽다E21미만 자체E21미만 합산E21미만 자체최저차%p 합산최저차%p'.split(),checks),
        ('고정20장','시드구분 시드수 묶음 적중 미적중 적중률% 계산% 전기계산% 중기계산% 최근계산% 상승횟수 고유선발수 고유적격수'.split(),rollup),
        ('설정간중복','시드구분 설정 선발결과해시 최초동일선택 적격설정'.split(),dedup)]:
        assert all(len(r)==len(head) for r in items),name
        write(name,[head]+items)
if __name__=='__main__':table()
