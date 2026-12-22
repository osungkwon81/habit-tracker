from extcalc import *
from report import saveCsv
def supplement():
    sets=[]
    def take(tag,field,label,indices,areas=None):
        pool=np.load(HERE/(tag+'.npz'));cover=pool if not areas else np.load(HERE/(areas+'.npz'))
        games=pool['games'];fair=cover['fair']
        for title,j,k in indices:
            v=pool[field].tolist().index(j) if field else j
            sets.append((title,games[:253,v,k],fair[:253,v,k]))
    take('panel2','cases','',[(name(j)+' + M021',j,1) for j in [33,51,153,45,125]],'panel2-fair')
    take('panel2-deep','cases','',[(name(j)+' + Z1',j,1) for j in [45,125]])
    take('hx2-out',None,'',[('H65 + M021',4,0)])
    take('x2-results','cases','',[(namex(j,k),j,k) for j,k in [(27,1),(5,1),(8,0)]])
    take('x2-extra','cases','',[(namex(13,0),13,0)])
    data=[];t=time.monotonic()
    for j,(nameid,g,cover) in enumerate(sets):
        stem=WORK/f'addenum{j}';out=WORK/f'addenum{j}.out'
        g.tofile(stem)
        subprocess.run([WORK/'all-draws',stem,out],check=True)
        hist=np.fromfile(out,'<i4').reshape(253,4,11)
        assert np.array_equal(D-hist[:,0,0],cover)
        assert np.all(hist.sum(-1)==D)
        assert np.all((hist@np.arange(11))==np.array([194130,11350,235,1])*10)
        data.append(hist)
        if j%3==2:print('supplement',j+1,round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
    old=np.load(HERE/'시드2전수검산.npz')
    rows=old['rows'].tolist()+[v[0] for v in sets]
    allhist=np.concatenate([old['hist'],np.stack(data,1)],1)
    assert len(rows)==len(set(rows))==20
    save('전수검산20종',hist=allhist,rows=rows)
    lines=[['방식','시드','회차','5등 이상 한 장 이상%','5등 이상 두 장 이상%','4등 이상 한 장 이상%','3등 이상 한 장 이상%','1등 한 장 이상%']]
    for title,v in zip(rows,allhist.mean(0)):
        p=100*(1-v[:,0]/D)
        lines.append([title,2,253,p[0],100*v[0,2:].sum()/D,*p[1:]])
    saveCsv('전수검산20종',lines)
if __name__=='__main__':supplement()
