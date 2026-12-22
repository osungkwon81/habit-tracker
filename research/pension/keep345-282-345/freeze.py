from train import *
import heapq
def shortlist(tmp,stage,n):
    meta=load(f'{stage}{n}.json')
    assert sha(f'{stage}{n}.lst')==meta['settings']
    assert sha(tmp/f'{stage}{n}.sealed')==meta['archive']
    assert sha(tmp/f'{stage}{n}.csv.gz')==meta['training']
    assert (tmp/f'{stage}{n}.sealed').stat().st_size==meta['kept']*late.size
    leaders=heapq.nlargest(100,(r for r in prior(tmp,stage,n) if r['family']!=99),key=rank)
    assert len(leaders)==100
    return leaders
def seal(tmp):
    fixed=load('preselected.json')
    parts=['plan.json','inputs.json','methods.json','checkpoints.json','preselected.json','progress.csv',
           'engine.hpp','signals.cpp','explore.cpp','issue.cpp','prepare.py','train.py','freeze.py','compare.py','evaluate.py']
    hashes={p:sha(p) for p in parts}
    state={}
    for n in arms:
        meta=load(f'learned{n}.json')
        pre=fixed[str(n)]
        for stage in ('fixed','learned'):
            path=f'{stage}{n}.json'
            item=load(path)
            hashes[path]=sha(path)
            assert item['kept']+item['duplicates']==(136640 if stage=='fixed' else 17280)
            if stage=='fixed':
                assert pre['metadata']==hashes[path]
                assert sha(tmp/f'{stage}{n}.sealed')==item['archive']
        chosen=heapq.nlargest(100,pre['shortlist']+shortlist(tmp,'learned',n),key=rank)
        assert chosen[0]==meta['top']['model']
        state[n]=dict(top=meta['top'],hundred=[v['id'] for v in chosen])
        print('Locked',n,chosen[0]['id'],vector(chosen[0]),vector(chosen[0],'p'),flush=True)
    save('locked.json',dict(when=utc(),data=state,hashes=hashes))
if __name__=='__main__':
    op,tmp=sys.argv[1],Path(sys.argv[2])
    if op=='prior':
        save('preselected.json',{n:dict(metadata=sha(f'fixed{n}.json'),shortlist=shortlist(tmp,'fixed',n)) for n in arms})
    elif op=='lock':seal(tmp)
    else:raise ValueError(op)
