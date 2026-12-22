from join_ep import *
import csv, re
def endrun():
    opened=read('등록.json')
    checks=read('집계검사.json')
    prev0=read(old/'종료기록.json')
    assert prev0['archive']==sha(old/'검증기록.json')
    assert [prev0['primary'],prev0['comparison']]==base[-2:]
    a,b,c=choices()
    defs0=[('O',defs('O')[0]),('X',defs('X')[0]),('W',defs('W')[0]),('M',more()[0]),('D',fuse_ep.more()[0])]
    items=focus()+[a['held']]
    refs=dict(retained=base[-2:],previous=str(old),source=prev0['archive'],selection=dict(primary=a['main'],retention=a['held'],cumulative=b['main'],together=c['main']),items={})
    title=(result/'결과.md').read_text()
    for link in re.findall(r'\]\(([^)]+)\)',title):assert (result/link).is_file()
    for ip,part in enumerate(['main','extra']):
        suffix='' if not ip else '추가'
        data=data3(part)
        for k in items:
            r=data[k];row=refs['items'].setdefault(k,{})
            assert k in title
            if k in codes:
                row['baselineSlot']=codes.index(k)
            else:
                tag=k[0];seq=dict(defs0)[tag]
                ind=seq.index(k)
                path=files(tag,part)
                par=Path(path+'.params').read_text().splitlines()[ind]
                assert row.setdefault('parameters',par)==par
                row['column']=ind;row[part+'file']=path+'.pick';row['shape']=[150,len(seq)]
            row[part]=dict(mean=r['mean'],up=r['up'],held=r['carry'],actual={l:r['bins']['최근'+str(l)] for l in [50,100,150]})
        with (result/'시작회차점검.csv').open(encoding='utf-8-sig') as f:
            for t in list(csv.reader(f))[1:]:
                if t[0]!=['기본','추가'][ip]:continue
                p=data[t[1]]['bins']['최근'+t[2]]
                assert np.allclose(np.array([t[x] for x in (4,5,7,8,9)],float),[*p['prob'],p['p'],p['solo'],p['jp']],rtol=0,atol=1e-9)
    save(result/'기준보존.json',refs)
    hash0={str(f):sha(f) for f in sorted(Path('.').rglob('*')) if f.is_file() and f.suffix!='.log' and '__pycache__' not in str(f)}
    save('검증기록.json',dict(files=hash0,previous=refs['source'],summary=checks,registered=opened,finishedChecks=time.time()))
    print(len(hash0),checks['settings'],time.time(),flush=True)
    assert len(hash0)>500
    for key,digest in read('검증기록.json')['files'].items():assert sha(key)==digest,key
    print('archive verified',time.time(),flush=True)
    time.sleep(max(0,opened['end']-time.time()))
    assert sha(result/'결과.md')==hash0[str(result/'결과.md')]
    save('종료기록.json',dict(start=opened['start'],stop=time.time(),retained=refs['retained'],selection=refs['selection'],registered=checks['settings'],archive=sha('검증기록.json'),report=sha(result/'결과.md'),changedApp=False))
    print('saved',time.time(),flush=True)
if __name__=='__main__':endrun()
