from compare import *
from prepare import src,benchmark
def read_draws():
    assert all(sha(p)==v for p,v in load('inputs.json').items())
    with src.open() as f: data=list(csv.DictReader(f,delimiter='\t'))
    with benchmark.open() as f: original=list(csv.DictReader(f))
    assert len(data)==len(original)==345
    truth=[];nums=[];hits=[]
    for r,(y,row) in enumerate(zip(data,original),1):
        assert int(y['round'])==int(row['round'])==r and row['actual']==y['number'] and y['group']==row['group']
        if r<31:continue
        target=int(y['number'])
        truth.append((r,int(y['group']),target))
        for i in range(4):
            x=int(row['set'+str(i+1)])
            nums.append(x)
            if r>282 and (x-target)%1000==0:
                assert x==target
                hits.append((4*(r-283)+i,target))
    assert len(hits)==5 and len({i//4 for i,_ in hits})==5 and sum(i%4<2 for i,_ in hits)==1
    return truth,nums,hits
def newgroup():
    return dict(count=0,ties=0,pairties=0,hist=[0]*6,sums=[0]*12)
def add(s,v):
    s['count']+=1;s['ties']+=int(v[11]==5);s['pairties']+=v[5]
    s['hist'][v[11]]+=1
    for i in range(12):s['sums'][i]+=v[i]
def evaluate(n,tmp,lock,baseline,truth,nums,hits,method,outlog):
    leaders=lock['data'][str(n)]
    chosen=leaders['top'];ids={v['id'] for v in chosen.values()}
    high=set(leaders['hundred'])
    groups={'model':newgroup(),'control':newgroup(),'top100':newgroup()}
    bests={};records={};pre={};families={};outcomes=set();tied_ids=[]
    issued=duplicates=0
    base=10**n
    for stage in ('fixed','learned'):
        manifest=load(f'{stage}{n}.json')
        issued+=manifest['kept'];duplicates+=manifest['duplicates']
        path=tmp/f'{stage}{n}.sealed'
        assert sha(path)==manifest['archive'] and sha(tmp/f'{stage}{n}.csv.gz')==manifest['training']
        with path.open('rb') as source:
            for row in prior(tmp,stage,n):
                ident,f=row['id'],row['family']
                raw=source.read(late.size)
                assert digest(raw)==row['later'] and serial.unpack_from(raw)[0]==ident
                k='control' if f==99 else 'model'
                v=baseline['p'][:3]+[0,0,0]+baseline['f'][:3]+[0,0,0]
                prefix=0
                for ix,target in hits:
                    x=serial.unpack_from(raw,4+4*ix)[0]
                    diff=x-target
                    assert diff%base==0
                    if f!=99:prefix=prefix*(1000000//base)+x//base
                    for h in range(3,6):
                        if diff%10**(h+1):break
                        v[h+6]+=1
                        if ix%4<2:v[h]+=1
                if k=='model':
                    outcomes.add(prefix)
                    if v[11]==5:tied_ids.append(ident)
                add(groups[k],v)
                if ident in high:add(groups['top100'],v)
                if f not in families:families[f]=newgroup()
                add(families[f],v)
                rankafter=(*reversed(v[8:12]),*reversed(v[2:6]),-ident)
                if k not in bests or rankafter>bests[k][0]:
                    bests[k]=(rankafter,ident)
                    records[k]=(row,raw,v)
                if ident in ids:
                    pre[ident]=(row,raw,v)
                outlog.writerow([n,ident,f,*v])
            assert not source.read(1)
    assert groups['top100']['count']==100 and groups['control']['count']==32768
    assert issued==groups['model']['count']+groups['control']['count'] and len(ids)==len(pre)
    summary=dict(n=n,issued=issued,duplicates=duplicates,groups=groups,distinct=len(outcomes),
                 possible=(10**(6-n))**5,ties=tied_ids)
    details=[]
    for key,title,record in [
        ('model','사전 대표',pre[chosen['model']['id']]),('best','후반 최고',records['model']),
        ('control','무작위 사전 대표',pre[chosen['control']['id']]),('randomBest','무작위 후반 최고',records['control'])]:
        row,raw,v=record
        later=late.unpack(raw)[1:]
        assert all((x-a)%base==0 for x,a in zip(later,nums[-252:]))
        draws=entries(later,truth[-63:])
        assert v==summarize(draws)
        item=line(key,title,n,row['id'],method[str(row['family'])],v,draws)
        item['train']=vector(row,'p')+vector(row)
        details.append(item)
    for family,s in families.items():
        row,raw,v=pre[chosen['family'+str(family)]['id']]
        assert summarize(entries(late.unpack(raw)[1:],truth[-63:]))==v
        s.update(dict(id=row['id'],v=v,train=vector(row,'p')+vector(row)))
    summary['families']=families
    print(n,'unique',issued,'best train',details[0]['id'],details[0]['f'],details[0]['p'],
          'best after',details[1]['id'],details[1]['f'],details[1]['p'],
          'model/random ties',groups['model']['ties'],groups['control']['ties'],flush=True)
    return summary,details
def main(tmp):
    lock=load('locked.json')
    assert all(sha(p)==v for p,v in lock['hashes'].items())
    save('opened.json',dict(start=utc(),lock=sha('locked.json')))
    truth,nums,hits=read_draws()
    draws=entries(nums,truth)
    a=line('A','기준 A',0,'A','기존 실험 기준',summarize(draws[-63:]),draws[-63:])
    a.update(train=summarize(draws[:-63]),segments=split_counts(draws))
    assert a['f']==[41,12,5,5,5,5] and a['p']==[18,4,1,1,1,1]
    report=dict(rows=[a],summary={},opportunities=[(283+i//4,1+i%4) for i,_ in hits],locked=lock['when'])
    method=load('methods.json')
    with gzip.open('scores.csv.gz','xt',compresslevel=1) as f:
        out=csv.writer(f);out.writerow(['n','id','family',*names])
        for n in arms:
            s,d=evaluate(n,tmp,lock,a,truth,nums,hits,method,out)
            report['summary'][n]=s
            report['rows'].extend(d)
    with open('families.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['끝 고정','방법','후보 수','1등 5회 유지','사전 대표']+[f'{c}세트 {g}등'+(' 이상' if g!='1' else '') for c in (2,4) for g in labels])
        for n,s in report['summary'].items():
            for fam,v in sorted(s['families'].items()):w.writerow([n,method[str(fam)],v['count'],v['ties'],v['id'],*v['v']])
    report.update(trialsPerArm=int(Path('progress.csv').read_text().splitlines()[-1].split(',')[1]),end=utc())
    save('results.json',report);dump_tables(report)
if __name__=='__main__':main(Path(sys.argv[1]))
