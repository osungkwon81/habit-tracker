from pathlib import Path
import gzip, hashlib, json, math
import numpy as np
from run import here, work, previous, incoming, names, read, grades

sel=json.loads((here/'selection.json').read_text())
lead=names.index(sel['primary'])
ref_dtype=np.dtype([('grades','u1',(3,5)),('positions','<u2',10)])
old=np.frombuffer(gzip.decompress((previous/'rounds.bin.gz').read_bytes()),dtype=ref_dtype).reshape(10,253,9)
extra=np.frombuffer(gzip.decompress((previous/'followup-rounds.bin.gz').read_bytes()),dtype=ref_dtype).reshape(2,253,5)
assert json.loads((previous/'followup.json').read_text())['methods'][0]=='C5'
draws=np.loadtxt(work/'draws.tsv',dtype=int)
assert np.array_equal(draws[:,0],np.arange(1,1254))
data=np.stack([read(p) for p in range(16)])
salts=[0,0x37e4ac51,0x6e6f76656c413031,0x6e6f76656c423032,0x5441494c41303031,0x5441494c42303032,
       0x513339344e455741,0x513339344e455742,*range(0x46313630434f5631,0x46313630434f5635),
       *range(0x46343846494e3031,0x46343846494e3035)]
f=np.empty((16,253,7,5),dtype=np.uint8)
stages=np.empty((16,253,3,5),dtype=np.uint16)
rare_events=[]
for p in range(16):
    folder,local=incoming(p)
    for i,row in enumerate(data[p]):
        r=i+1001;raw=(folder/f'{local}-{r}.bin').read_bytes()
        assert len(raw)==96444 and int.from_bytes(raw[:8],'big')==int(row['seed'])==((0x145b2+r*1000003)^salts[p])
        pool=np.frombuffer(raw,dtype='>u8',offset=8,count=12000).astype(np.uint64)
        middle=row['middle'];head=row['head'];pick=row['choices']
        assert len(set(head))==160 and len(set(middle))==48 and set(middle).issubset(head) and np.array_equal(pool[middle],row['masks'])
        truth=grades(pool,draws[r-1])
        for k,vals in enumerate([truth,truth[head],truth[middle]]):
            stages[p,i,k]=np.bincount(vals,minlength=6)[1:]
        assert np.all(stages[p,i,:-1]>=stages[p,i,1:])
        for j in range(7):
            assert len(set(pick[j]))==10 and pick[j].max()<48
            f[p,i,j]=np.bincount(truth[middle[pick[j]]],minlength=6)[1:]
        if p<12:
            ref=old[p,i,4] if p<10 else extra[p-10,i,0]
            assert np.array_equal(ref['positions'],middle[pick[0]])
            assert np.array_equal(ref['grades'],np.vstack((stages[p,i,1:],f[p,i,0])))
        if p>=12 and stages[p,i,2,:3].any():
            rare_events.append(dict(round=r,seedPanel=p,middle1to3=stages[p,i,2,:3].tolist(),
                                    finals1to3=f[p,i,:,:3].tolist()))
assert np.all(f<=stages[:,:,2,None,:])
assert np.all(data[12:]['fair']>0) and np.all(data[12:]['fair']<=8145060)
assert np.all(data[12:]['fair'][:,:,1]>=data[12:]['fair'][:,:,0])
assert np.all(data[12:]['fair'][:,:,5]+4072>=data[12:]['fair'][:,:,1])
covered=data['fair']
h=(f.sum(axis=-1)>0).astype(int)
chance=np.array([1-math.comb(48-k,10)/math.comb(48,10) if k<=38 else 1. for k in range(49)])
def stats(panels,a=0,b=253,fair=False):
    stage=stages[panels,a:b];cut=f[panels,a:b];hist=h[panels,a:b];nb=hist.shape[0]*hist.shape[1]
    midk=stage[:,:,2].sum(axis=-1);den=int((midk>0).sum())
    tally=hist.sum(axis=(0,1));expect=chance[midk].sum()
    weights=np.random.default_rng(481020261208).multinomial(b-a,np.full(b-a,1/(b-a)),size=30000)
    totals=stage.sum(axis=(0,1))
    result=dict(n=nb,draws=b-a,common48Hits=den,raw160mid1to5=totals.tolist(),randomExpectedHits=expect,
                randomExpectedPct=100*expect/nb,randomExpectedSurvival=100*expect/den,
                models={},primaryComparison={})
    for j,name in enumerate(names):
        v=dict(hits=int(tally[j]),rate=100*tally[j]/nb,survival=100*tally[j]/den,
               grades1to5=cut[:,:,j].sum(axis=(0,1)).tolist(),bySeed=hist[:,:,j].sum(axis=1).tolist())
        if fair:v['fairPct']=100*covered[panels,a:b,j].mean()/8145060
        result['models'][name]=v
    for comp in (0,6):
        d=(hist[:,:,lead]-hist[:,:,comp]).sum(axis=0)
        weighted=weights@d;denom=weights@(midk>0).sum(axis=0)
        result['primaryComparison'][names[comp]]=dict(diffPp=100*d.sum()/nb,
                ci95=np.quantile(weighted*100/nb,[.025,.975]).tolist(),conditionalDiffPp=100*d.sum()/den,
                conditionalCI95=np.quantile(weighted*100/denom,[.025,.975]).tolist(),
                wins=int((hist[:,:,lead]>hist[:,:,comp]).sum()),losses=int((hist[:,:,lead]<hist[:,:,comp]).sum()))
    return result
parts=dict(selection=stats(slice(0,4),0,170),later=stats(slice(0,4),170),otherOld=stats(slice(4,12)),
           oldAll=stats(slice(0,12)),fresh=stats(slice(12,16),fair=True),freshLater=stats(slice(12,16),170,fair=True))
assert [parts['selection']['models'][n]['hits'] for n in names]==sel['hits']
with gzip.GzipFile(filename=str(here/'rounds.bin.gz'),mode='wb',mtime=0) as z:z.write(data.tobytes())
with gzip.GzipFile(filename=str(here/'stage-grades.bin.gz'),mode='wb',mtime=0) as z:z.write(stages.astype('<u2').tobytes()+f.tobytes())
paths=[here/file for file in ['plan.md','prepare.py','final10.cpp','run.py','report.py','selection.json','rounds.bin.gz','stage-grades.bin.gz']]
paths += [previous/f for f in ['summary.json','followup.json','first160.cpp','rounds.bin.gz','followup-rounds.bin.gz']]
paths += [here.parent/name for name in ['1001-1253-case394-1000-20261208/family.cpp',
          '1001-1253-overlap50-tail1000-20261208/compare.cpp','1001-1253-overlap50-tail1000-20261208/Freeze.java',
          '1001-1253-raw-overlap-20261208/RawCases.java','1001-1253-current-ten-20261207/source.zip',
          '1001-1250-case10-exact-swap-20261207/optimizer.cpp']]
summary=dict(primary=names[lead],methods=names,sections=parts,rareEvents=rare_events,
             archivedControlBatches=3036,independentDraws=253,
             archives=dict(rounds='16 x 253 records; little endian structured dtype in run.py',
                           stageGrades='u16[16,253,3,5] raw/head/middle then u8[16,253,7,5] final by method; grades 1 through 5'),
             hashes={str(p.relative_to(here.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
(here/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for part,s in parts.items():
    print(part,s['n'],s['common48Hits'],[v['hits'] for v in s['models'].values()])
print(parts['fresh'])
