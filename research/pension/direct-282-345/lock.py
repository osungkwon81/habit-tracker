from pool import *
def freeze(directory):
    directory=Path(directory)
    assert not Path('locked.json').exists() and not Path('opened.json').exists()
    last=Path('search.csv').read_text().splitlines()[-1].split(',')
    assert int(last[1])==len(Path('trained.lst').read_text().splitlines()) and int(last[1])>0
    train('trained',directory)
    profiles={}
    meta={}
    later={}
    names=json.loads(Path('families.json').read_text())
    for file,want in json.loads(Path('inputs.json').read_text()).items():assert hashfile(file)==want
    for b in BLOCKS:
        src=json.loads(Path('prior-'+b+'.json').read_text())
        for file,want in src['files'].items():assert hashfile(file)==want
        hashes=hashfile(directory/(b+'.sealed'))
        assert hashes==src['forecasts']
        later[b]=hashes
        for row in read('prior-'+b+'.csv.gz'):
            idx=row['id']
            assert idx not in meta
            meta[idx]=row
            profiles.setdefault(profile(row),[]).append(row)
    chosen={};summary={}
    for name,cases in sorted(profiles.items()):
        best=min(cases,key=tier)
        chosen[name]=best['id']
        summary[name]=dict(total=len(cases),distinct=len(set(r['digest'] for r in cases)),
                        later=len(set(r['forward'] for r in cases)))
        print(name,summary[name],best['id'],values(best,'p'),values(best),flush=True)
    for f,family in enumerate(names):
        chosen['group'+str(f)]=min((r for r in meta.values() if r['family']==f),key=tier)['id']
    for kind in (0,1,2):
        chosen['kind'+str(kind)]=min((r for r in profiles['same'] if r['kind']==kind),key=tier)['id']
    for r in meta.values():
        label=profile(r)
        if label in ('same','control'):
            assert values(r)[0]==139 and values(r,'p')[0]==66
    stamp={p.name:hashfile(p) for p in sorted(Path('.').iterdir()) if p.is_file() and not p.name.startswith('.')}
    bundle=dict(time=now(),step=int(last[0]),kept=int(last[1]),total=len(meta),groups=summary,
                forecasts=later,selected=chosen,leaders={name:meta[idx] for name,idx in chosen.items()},files=stamp)
    with open('locked.json','x') as file:json.dump(bundle,file,indent=2)
    print('Locked',bundle['time'],hashfile('locked.json'),flush=True)
if __name__=='__main__':freeze(sys.argv[1])
