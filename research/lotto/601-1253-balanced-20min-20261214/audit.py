from screen import WORK,HERE,POOL,OUT,DRAWS,write_json
from field import others
from metrics import compare,merge
import hashlib,json,numpy as np
from pathlib import Path
def audit():
    passed=0
    for n in range(1,4):
        field=np.load(HERE/f'fresh{n}-field.npz')
        ref=np.load(HERE/f'fresh{n}.npz')
        for i,p in enumerate(field['panels']):
            rest=np.fromfile(WORK/f'missing-{p}.out',OUT).reshape(253,len(others))
            games=np.empty((253,389,10),dtype='u8')
            games[:,ref['methods']]=ref['games'][i]
            games[:,others]=rest['games']
            for j,r in enumerate(range(1001,1254)):
                pool=np.fromfile(WORK/f'{p}-{r}.bin',POOL,count=1)[0]
                masks=pool['features']['mask'].astype('u8')
                assert np.isin(games[j,:388],masks,kind='sort').all()
                nums=DRAWS[r-1,1:]
                b=[(games[j] & (1<<(int(k)-1)))!=0 for k in nums]
                hit=np.sum(b[:6],axis=0)
                prizes=np.array([0,0,0,5,4,3,1])[hit]
                prizes[(hit==5)&b[6]]=2
                assert np.array_equal(prizes,field['grades'][i,j])
                passed+=384
    assert passed==384*3036
    print('Audited',passed,'candidate batches',flush=True)
    return passed

def sensitivity():
    out={}
    for name,tags in [('early',['early']),('legacy',['legacy']),('fresh',['fresh1','fresh2','fresh3']),('stress',['stress1'])]:
        d=merge(tags)
        out[name]=compare(d,32,[0,388,385])
    return out

if __name__=='__main__':
    passed=audit()
    write_json('audit.json',dict(passed=passed,b032=sensitivity()))
