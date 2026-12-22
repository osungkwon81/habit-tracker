import csv, json
from pathlib import Path
from train import load,sha,utc
data=load('results.json')
lock=load('locked.json')
opened=load('opened.json')
assert opened['lock']==sha('locked.json') and lock['when']<=opened['start']<=data['end']
assert data['locked']==lock['when']
with Path('comparison.csv').open(encoding='utf-8-sig') as f:assert sum(1 for _ in csv.reader(f))==27
with Path('rounds.csv').open(encoding='utf-8-sig') as f:assert sum(1 for _ in csv.reader(f))==820
base=data['rows'][0]
for item in data['rows']:
    n=item['n']
    assert len(item['draws'])==63
    for k,idx,field in [(2,'p','pair'),(4,'f','four')]:
        levels=[]
        for r,(day,a) in enumerate(zip(item['draws'],base['draws']),283):
            assert day['round']==r and day['actual']==a['actual']
            if n:assert all(t[-n:]==original[-n:] for t,original in zip(day['tickets'],a['tickets']))
            levels.append(max((m for m in range(1,7) if any(
                x.endswith(day['actual'][-m:]) for x in day['tickets'][:k])),default=0))
            assert levels[-1]==day[field]
        assert [levels.count(m) for m in range(1,7)]==item['single_'+idx]
        assert [sum(x>=m for x in levels) for m in range(1,7)]==item[idx]
        assert item[idx][:n]==base[idx][:n]
    if item['key'] in ('model','control'):
        assert item['id']==lock['data'][str(n)]['top'][item['key']]['id']
for n,s in data['summary'].items():
    assert s['issued']+s['duplicates']==153920
    assert s['groups']['model']['count']+s['groups']['control']['count']==s['issued']
    assert sum(item['count'] for item in s['families'].values())==s['issued']
    assert len(s['ties'])==s['groups']['model']['ties']
    for key,value in s['groups'].items():
        assert sum(value['hist'])==value['count'] and value['hist'][5]==value['ties']
        assert value['sums'][5]==value['pairties']
        assert sum(i*c for i,c in enumerate(value['hist']))==value['sums'][11]
    print(n,s['groups']['model']['count'],s['groups']['model']['hist'],s['distinct'],s['possible'],
          'mean',[(k,round(x['sums'][11]/x['count'],5)) for k,x in s['groups'].items()])
def inline(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
content=Path('template.html.in').read_text().replace('__RESULT__',inline(data)).replace('__METHODS__',inline(load('methods.json')))
content=content.replace('/* RENDER */',Path('view.js').read_text())
assert '__RESULT__' not in content and '__METHODS__' not in content and '/* RENDER */' not in content
with open('report.html','x') as f:f.write(content)
with open('manifest.sha256','x') as f:
    for path in sorted(Path('.').iterdir()):
        if path.is_file() and path.name!='manifest.sha256':print(sha(path),path.name,sep='  ',file=f)
print('A training',base['train'],'opportunities',data['opportunities'])
print('Finished',utc())
