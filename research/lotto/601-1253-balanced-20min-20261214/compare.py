from screen import HERE, WORK, OUT, POOL, DRAWS, WIN, BONUS, records, evaluate, generate, counts, write_json
from pathlib import Path
import time,sys,gzip,json,hashlib,math
import numpy as np

PREV=HERE.parent/'1001-1253-current-ten-20261207'
FROZEN=json.loads((HERE/'frozen.json').read_text())
assert FROZEN['primary']==128
assert FROZEN['scriptSha']==hashlib.sha256((HERE/'balanced.cpp').read_bytes()).hexdigest()
assert FROZEN['planSha']==hashlib.sha256((HERE/'plan.md').read_bytes()).hexdigest()
IDS=sorted(FROZEN['models']+[32,96])
assert len(set(IDS))==len(IDS)
SLICES={'legacy':([0,1],1001,1253),'fresh1':([2,3,4,5],1001,1253),'fresh2':([6,7,8,9],1001,1253),
        'fresh3':([10,11,12,13],1001,1253),'early':([2,3,4,5],321,600),
        'stress1':([14,15,16,17],1001,1253),'stress2':([18,19,20,21],1001,1253)}
def seed_for(p,r):
    salt=[0,0x37e4ac51][p] if p<2 else (0x42414C3230313400+p-1)
    return (0x145B2+r*1000003)^salt
def check_data(folder,panels,a,b,tag):
    rec=records(panels,a,b,IDS,tag)
    assert np.all(rec['covered']>0) and np.all(rec['covered']<8145060)
    base=IDS.index(0); fix=IDS.index(384); auto=IDS.index(388)
    assert np.array_equal(rec['games'][:,:,base,:5],rec['games'][:,:,fix,:5])
    prior={}
    if tag=='legacy':
        with gzip.open(PREV/'rounds.jsonl.gz','rt') as f:
            prior={(v['seedIndex'],v['round']):v for v in map(json.loads,f)}
    stage=np.empty((len(panels),b-a+1,3,5),dtype='u2')
    hashes=[]
    for j,p in enumerate(panels):
        for i,r in enumerate(range(a,b+1)):
            row=rec[j,i]
            data=(folder/f'{p}-{r}.bin').read_bytes()
            assert len(data)==POOL.itemsize
            raw=np.frombuffer(data,POOL)[0]
            h=raw['hash'].decode()
            assert int(raw['seed'])==seed_for(p,r)
            assert np.array_equal(raw['app'][:10],row['games'][base]) and np.array_equal(raw['auto'],row['games'][auto])
            masks=raw['features']['mask'].astype('u8')
            assert np.all(np.diff(raw['features']['scores'][:,0])<=0.0)
            assert np.isin(row['games'][:auto],masks,kind='sort').all()
            current=evaluate(masks[None,None,:],r,r).ravel()
            uniform=evaluate(raw['uniform'][None,None,:].astype('u8'),r,r).ravel()
            for z,grades in enumerate([current,current[:260],uniform]):
                stage[j,i,z]=np.bincount(grades,minlength=6)[1:]
            if prior:
                ref=prior[p,r]
                assert ref['through']==r-1 and h==ref['historySha256']
                assert row['games'][base].tolist()==ref['portfolios'][0] and row['games'][auto].tolist()==ref['portfolios'][2]
                assert stage[j,i].sum(axis=-1).tolist()==ref['rawTopUniformHits'][0]
                assert int(row['covered'][base])==ref['covered'][0]
            hashes.append([p,r,int(raw['seed']),h,hashlib.sha256(data).hexdigest()])
    archive=folder/f'{tag}.npz'
    np.savez_compressed(archive,methods=np.array(IDS),panels=panels,rounds=np.arange(a,b+1),games=rec['games'],
                        covered=rec['covered'],stages=stage,grades=evaluate(rec['games'],a,b))
    (HERE/f'{tag}-inputs.json.gz').write_bytes(gzip.compress(json.dumps(hashes,separators=(',',':')).encode(),mtime=0))
    (HERE/archive.name).write_bytes(archive.read_bytes())
    print(tag, 'matched',len(hashes),'input groups, controls and final picks',time.strftime('%H:%M:%S'),flush=True)
def main(tag):
    panels,a,b=SLICES[tag]
    if '--check-existing' not in sys.argv:
        generate(panels,a,b,IDS,tag)
    check_data(WORK,panels,a,b,tag)
if __name__=='__main__':
    if sys.argv[2]=='stress1':
        IDS=sorted(set(IDS+[json.loads((HERE/'field-summary.json').read_text())['empirical']]))
    main(sys.argv[2])
