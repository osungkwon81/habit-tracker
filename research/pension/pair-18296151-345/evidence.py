import csv,hashlib,json
from pathlib import Path
d=json.loads(Path('metrics.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for name,expected in json.loads(Path('sources.json').read_text()).items():
    assert sha(name)==expected
h=[int(l.split()[1]) for l in Path('history.dat').read_text().splitlines()]
assert len(h)==345
result={}
for k in d['models']:
    raw=Path('issued-'+k+'.dat').read_text().splitlines()
    assert len(raw)==344
    score={'all':[0]*12,'late':[0]*12}
    for r,line in enumerate(raw,2):
        j,*nums=map(int,line.split())
        assert r==j and len(nums)==4
        for n in (2,4):
            for t in range(1,7):
                ok=int(any((x-h[r-1])%(10**t)==0 for x in nums[:n]))
                index=(0 if n==2 else 6)+t-1
                score['all'][index]+=ok
                if r>=283:score['late'][index]+=ok
    for scope in score:
        assert score[scope]==d['models'][k][scope]['v']
    if k not in ('A','P'):
        assert d['models'][k]['valid']==344
        if k[-1]=='4':
            result[k]=dict(stages=[{'code':c,'id':d['details'][c]['params']['id'],'weights':d['details'][c]['params']['config']} for c in [k[0]+str(i) for i in range(1,5)]],
               scores=score,issued=sha('issued-'+k+'.dat'),first4wins=d['models'][k]['firsts'][1],both=all(d['models'][k][s]['pass'][0] for s in score))
assert result['H4']['both'] and not result['T4']['both']
hp,hf=d['models']['H4']['firsts']
pp,pf=d['models']['P']['firsts']
assert hf==pf and len(hp)==len(pp)==9
assert set(hp)-set(pp)=={302} and set(pp)-set(hp)=={334}
result['H4']['first2FirstPrizeChanges']={'lost':[334],'gained':[302]}
assert all(d['models']['H4'][s]['minus']==[] for s in ['all','late'])
assert all(not d['models']['T'+str(i)]['late']['pass'][0] for i in range(1,5))
Path('final-rules.json').write_text(json.dumps(result,indent=2))
print('Inputs unchanged. 10 histories verified by suffix remainders. All eight selected paths meet issuance rules. H4 retains all P four-set firsts and four-set 6+ matches.')
files=sorted(x for x in Path('.').iterdir() if x.is_file() and x.name!='manifest.sha256')
Path('manifest.sha256').write_text(''.join(sha(x)+'  '+x.name+'\n' for x in files))
