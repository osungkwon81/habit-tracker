from rank import *
import csv
def validate():
    reg=read('실험등록.json')
    for p,digest in reg['inputs'].items():assert sha(p)==digest,p
    plan=read(result/'선발확정.json')
    for p,digest in {**plan['hashes'],**plan['source']}.items():assert sha(p)==digest,p
    verified=0
    for part,prefix0 in [('main',''),('extra','추가')]:
        rows=read(result/(prefix0+'요약.json'))['data']
        with (result/(prefix0+'기간별비교.csv')).open(encoding='utf-8-sig') as f:
            c=list(csv.reader(f))[1:]
        assert len(c)==5*len(rows)
        for row in c:
            b=rows[row[0]]['bins'][row[1]]
            assert np.allclose([b['p'],b['solo'],b['jp'],*b['prob']],np.array([row[i] for i in [4,7,10,11,12]],float),atol=1e-10,rtol=0)
            assert b['b']+int(row[2])*int(row[1][-2:] if row[1].endswith('50') and '150' not in row[1] else row[1][-3:])-b['m']==b['j']
        for k,q in rows.items():
            a=q['bins']
            if k not in codes:
                assert not(np.diff(np.array([a[t]['prob'] for t in ['초기50','중간50','최근50']]),axis=0)>0).all()
            for f in ['b','h','j','m']:
                assert a['중간50'][f]+a['최근50'][f]==a['최근100'][f]
                assert a['최근100'][f]+a['초기50'][f]==a['최근150'][f]
        selected=read(result/(prefix0+'전체선발검산.json'))
        for p,digest in selected['input'].items():assert sha(p)==digest
        verified+=selected['count']
    print(len(rows),verified,'validated',int(time.time()))
    return verified
if __name__=='__main__':
    verified=validate()
    paths=[p for p in work.iterdir() if p.is_file()]+[p for p in result.rglob('*') if p.is_file()]+[p for p in (work/'runs').rglob('*') if p.is_file()]+[p for p in (work/'state').iterdir() if p.is_file()]
    assert not Path('검증기록.json').exists()
    hashes={str(p.resolve().relative_to(work)):sha(p) for p in paths}
    save('검증기록.json',dict(start=1797587825,finished=time.time(),planned_end=1797591425,checked=verified,files=hashes))
    print(len(hashes),int(time.time()))
