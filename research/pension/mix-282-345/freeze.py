import sys,json,csv
from pathlib import Path
from scoring import sha,utc,read,BASE,key,train,specs,vals,strict,individual
from specs import build
from inputs import verify

PARTS=['fixed','nested','boot','extra']
def get_exe(directory,name):
    return str(Path(directory)/{'nested':'nested','extra':'extension'}.get(name,'issue'))
def table():
    all_train={}
    for method in PARTS:
        for r in read('train-'+method+'.csv.gz'):
            assert r['id'] not in all_train
            all_train[r['id']]=r
    return all_train
def lock(directory):
    assert not any(Path(n).exists() for n in ['later.dat','later-truth.dat','freeze.json'])
    with open('beam.csv') as f:
        final=list(csv.DictReader(f))
    last=Path('iterations.csv').read_text().splitlines()[-1].split(',')
    assert int(last[-1])==len(final) and int(last[0])>max(int(s['step']) for s in final)
    assert Path('fitted-boot.json').is_file()
    extra=list(read('extra-hits.csv'))
    extra_end=Path('extra-progress.csv').read_text().splitlines()[-1].split(',')
    assert int(extra_end[2])==len(extra)
    train('extra',get_exe(directory,'extra'))
    trained=table()
    base=trained[BASE]
    inputs=json.loads(Path('input.json').read_text())
    assert inputs['source']==verify()
    files={}
    for name in PARTS:
        fit=json.loads(Path('fitted-'+name+'.json').read_text())
        assert fit['executable']==sha(get_exe(directory,name))
        for f,v in fit['hashes'].items():assert sha(f)==v
        files.update(fit['hashes'])
    choices={}
    applicable=[r for r in trained.values() if r['family'] and r['trio']]
    def choose(rows):
        return min(rows,key=lambda r:key(r,base))['id']
    choices['primary']=choose(applicable)
    choices['auxiliary']=json.loads(Path('earlier.json').read_text())['all']['id']
    def fold_key(r):
        return (r['lost'],-r['safe'],-r['up'],*[-v for v in vals(r)[1:][::-1]],*[-v for v in vals(r,'p')[1:][::-1]],r['id'])
    stable=min([r for r in extra if trained[r['id']]['trio']],key=fold_key)
    choices['extension']=stable['id']
    print('Extra internal comparison',stable)
    for f in range(1,25):
        group=[r for r in applicable if r['family']==f]
        if group:choices['family'+str(f)]=choose(group)
    assert trained[choices['auxiliary']]['trio']==1
    for p in sorted(Path('.').iterdir()):
        if p.is_file() and not p.name.startswith('.'):files[p.name]=sha(p)
    def uniq(pool):return len({r['digest'] for r in pool})
    selected=[r for r in applicable if strict(vals(base),vals(r))]
    summary=dict(created=utc(),proposals=int(last[0]),retained=len(final),
                 extraSteps=int(extra_end[0]),extraEligible=int(extra_end[1]),extraKept=len(extra),extraLeader=stable,
                 count=len(trained)-4,trio=len(applicable),
                 distinct=uniq(r for r in trained.values() if r['family']),
                 distinctTrio=uniq(applicable),distinctStrict=uniq(selected),
                 choices=choices,trainPrimary=trained[choices['primary']],trainAuxiliary=trained[choices['auxiliary']],
                 hashes=files)
    with open('freeze.json','x') as f:json.dump(summary,f,indent=2)
    print('Locked',summary['created'],summary['count'],summary['distinct'],summary['trio'],summary['distinctTrio'],summary['distinctStrict'])
    print('Primary',summary['trainPrimary'])
    print('Auxiliary',summary['trainAuxiliary'])
    print('Hash',sha('freeze.json'))
if __name__=='__main__':lock(sys.argv[1])
