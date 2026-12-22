from review import *
from itertools import islice
assert not Path('frozen.json').exists()
data={}
for n in range(1,11):
    data.update(json.loads(Path('review'+str(n)+'.json').read_text())['results'])
for k,q in data.items():
    assert sha('selected-'+k+'.dat')==q['configHash'] and sha('dev-'+k+'.dat')==q['pathHash']
def primary(t):
    candidates=[c for c in data if c[0]==t]
    return max(candidates,key=lambda k:(data[k]['score'],-int(k[1:])))
best={t:primary(t) for t in 'RBH'}
files=['protocol.json','prior.in','overlay.in','review.py','lock.py','common5.hpp','search5.hpp','distinct.hpp','../pair-18296151-345/common.hpp','../adaptive-six-345/base.hpp']
files+=[str(p) for g in ['*.cpp','*irst*.hpp','anchor*.hpp','rule*.hpp','change*.txt','selected-*.dat','dev-*.dat','review*.json'] for p in sorted(Path('.').glob(g))]
obj=dict(time=int(time.time()),chosen=best,models=data,attempts=sum(q['attempts'] for q in data.values()),distinct=sum(q['distinct'] for q in data.values()),hashes={k:sha(k) for k in files})
Path('frozen.json').write_text(json.dumps(obj,indent=2))
print(best,obj['attempts'],obj['distinct'],sha('frozen.json'),flush=True)
