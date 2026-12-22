from join_ep import *
import csv
def study():
    with (result/'설정간중복.csv').open(encoding='utf-8-sig') as f:
        eligible={row[1] for row in list(csv.reader(f))[1:] if row[0]=='기본' and row[4]=='True'}
    assert len(eligible)==10572
    rows=[];diffs=[];history={};references=extended()
    for part in ['main','extra']:
        d=data3(part)
        label='기본' if part=='main' else '추가'
        unit=71 if part=='main' else 10
        for key in codes:
            assert d[key]['safe']<=unit*150
        paths=[k for k in d if k not in codes]
        for kind,pool in [('전체',paths),('7장 이상 설정',[k for k in paths if k in eligible])]+[(q,[k for k in paths if k in eligible and k.startswith(q+'-')]) for q in 'OXWMD']:
            bins=np.array([[d[k]['bins'][t]['prob'] for t in ['초기50','중간50','최근50']] for k in pool])
            gap=np.diff(bins,axis=1)
            ct=np.sum((gap>0).all(axis=1),axis=0)
            ups=np.array([d[k]['up'] for k in pool])
            keep=np.array([d[k]['carry'] for k in pool])
            downward=np.array([d[k]['down'] for k in pool])
            means=np.array([d[k]['mean'] for k in pool])
            higher=((means>d['E-P7-21']['mean']).all(1))
            r02=d['E-P7-02']['up'];r21=d['E-P7-21']['up']
            assert np.all(means>=np.array(d['E-P7-21']['mean'])-1e-10)
            rows.append([label,kind,len(pool),int(ct[0]),int(ct[1]),int((gap>0).all((1,2)).sum()),int((gap[:,1]<0).all(1).sum()),float(gap[:,1,1].max()),ups.max(),int((ups>=r02).sum()),
                         int(((ups>r21)&higher).sum()),int(((ups>r21)&higher&(keep>d['E-P7-21']['carry'])&(downward<=d['E-P7-21']['down'])).sum())])
        anchors=[]
        with (result/'핵심회차별.csv').open(encoding='utf-8-sig') as f:
            anchors=[float(r[5]) for r in list(csv.reader(f))[1:] if r[0]==label and r[1]=='E-P7-21']
        fixed=np.array(anchors).reshape(3,50).mean(1)
        assert len(anchors)==150
        for key in references:
            b=d[key]['bins']
            a=np.array([b[t]['prob'] for t in ['초기50','중간50','최근50']])
            u=a[:,1]-fixed
            assert np.allclose(u,[b[t]['add'] for t in ['초기50','중간50','최근50']],atol=1e-10)
            delta=lambda y:y[2]-y[1]
            diffs.append([label,key,*fixed,*u,*a[:,1],delta(fixed),delta(u),delta(a[:,1]),delta(a[:,0])])
        for sub in ['','보조','직결']:
            k=read(result/(sub+'관측참고.json'))['eligible_top']
            history.setdefault(k,{})[part]=dict(bins=d[k]['bins'],up=d[k]['up'],mean=d[k]['mean'])
        print(label,rows[-7:-5],time.time(),flush=True)
    write('동시상승조건',[['시드구분','후보군','설정','자체3구간상승','합산3구간상승','동시3구간상승','중기대비최근동시하락','중기대비최근합산최대차%p','동시상승최대','동시상승E02이상','두평균과동시상승E21초과','앞조건및유지증가와동시하락감소또는동률']]+rows)
    write('합산변화분해',[['시드구분','방식','전기고정%','중기고정%','최근고정%','전기추가%','중기추가%','최근추가%','전기합산%','중기합산%','최근합산%','최근고정차%p','최근추가차%p','최근합산차%p','최근자체차%p']]+diffs)
    save(result/'사후비교.json',history)
if __name__=='__main__':study()
