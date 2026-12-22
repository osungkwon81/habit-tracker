from join_ep import *
import csv
def details():
    path=result/'단독회차통합.csv'
    rows=list(csv.reader(path.open(encoding='utf-8-sig')))[1:]
    out=[]
    names=focus()+[choices()[0]['held']]
    recorded=[]
    for ib,part in enumerate(('main','extra')):
        lbl=['기본','추가'][ib]
        seq=groups[ib]
        data=data3(part)
        h=extract3(part,names)
        s,v,g=arrays('W',part)
        a=v[np.arange(len(seq))[:,None,None],np.arange(150)[None,:,None],h]
        del v,g
        sect=[]
        for j,key in enumerate(names):
            b=data[key]['bins']
            seasons=[[round(z,6) for z in b[p]['prob']] for p in ['초기50','중간50','최근50']]
            wins={r[2]:list(map(int,r[6].split())) for r in rows if r[0]==lbl and r[1]==key}
            assert len(wins)==len(seq)
            measures=[]
            for w in [150,100,50]:
                z=a[:,-w:,j];p=b['최근'+str(w)]
                rise=(np.diff(z,axis=1)>0).all(-1)
                held=(rise[:,:-1]&(z[:,2:]>z[:,:-2]).all(-1)).sum()
                assert int(p['b'])==sum(t>=1255-w for s0 in wins.values() for t in s0)
                assert np.allclose(z.mean((0,1))*100/N,p['prob'],atol=1e-10)
                if w==150:assert data[key]['up']==rise.sum() and held==data[key]['carry']
                meas=[*[round(z,7) for z in p['prob']],int(rise.sum()),int(held),int(p['h']),int(p['b']),int(p['j']),int(p['m'])]
                measures.append(meas)
                recorded.append([lbl,key,w,len(seq),*meas])
            sect.append(dict(k=key,m=measures,q=seasons,solo=wins))
        out.append(sect)
    write('기간별동시상승',[['시드구분','방식','최근회차','시드수','자체확률%','합산확률%','동시상승','다음도유지','자체적중','단독적중','합산적중','고정20장실패']]+recorded)
    save(result/'세부자료.json',out)
if __name__=='__main__':details()
