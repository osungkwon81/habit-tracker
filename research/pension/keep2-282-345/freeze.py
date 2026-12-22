from train import *
def freeze(tmp):
    assert not Path('locked.json').exists() and not Path('opened.json').exists()
    iterations,n,seconds=map(int,Path('progress.csv').read_text().splitlines()[-1].split(','))
    assert n==len(Path('learned.lst').read_text().splitlines())
    train('learned',tmp)
    paths={}
    for k,v in json.loads(Path('inputs.json').read_text()).items():assert digest(k)==v
    counts={};primary={}
    for s in ['fixed','learned']:
        meta=json.loads(Path(s+'.json').read_text())
        assert meta['program']==digest(Path(tmp)/'issue')
        paths[s]=meta['packet']
        for f,h in meta['files'].items():assert digest(f)==h
        for row in read('prior-'+s+'.csv.gz'):
            i=row['id'];f=row['family'];kind=row['kind']
            assert i not in counts
            counts[i]=row
            methods=['control'] if f==0 else ['winner','kind'+str(kind),'group'+str(f),'adaptive' if f>20 else 'fixed']
            for key in methods:
                if key not in primary or rank(row)<rank(primary[key]):primary[key]=row
    assert len(primary)==41
    summary={}
    for category in ['test','random']:
        seq=[r for r in counts.values() if (category=='random')==(r['family']==0)]
        summary[category]={'settings':len(seq),'unique':len(set(r['full'] for r in seq)),
                           'targets':len(set(r['later'] for r in seq))}
    pins={file.name:digest(file) for file in sorted(Path().iterdir()) if file.is_file() and not file.name.startswith('.')}
    state={'timestamp':now(),'sampled':iterations,'accepted':n,'seconds':seconds,'counts':summary,'packets':paths,
           'files':pins,'leaders':{k:r['id'] for k,r in primary.items()},'details':primary}
    with open('locked.json','x') as f:json.dump(state,f,indent=2)
    print('Frozen',state['timestamp'],iterations,summary,digest('locked.json'))
    for key in ['winner','fixed','adaptive','control']:
        r=primary[key];print('Training',key,r['id'],values(r,'p'),values(r))
if __name__=='__main__':freeze(sys.argv[1])
