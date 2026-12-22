import csv,collections
def read(name):
    with open(name,encoding='utf8') as inp:
        yield from csv.DictReader(inp)
audit={a:[] for a in ['A','B']}
for r in read('audit.csv'):
    if r['id']==r['canonical']:
        audit['AB'[int(r['arm'])]].append((int(r['id']),int(r['depth']),int(r['hits'])))
stats={int(r['id']):{k:int(v) for k,v in r.items()} for r in read('screen.csv') if r['test']=='1'}
assert len(stats)==28429
sources=collections.defaultdict(list)
for arm,other,goal in [('A','B',10),('B','A',8)]:
    for depth in [3,4]:
        rows=[i for i,d,h in audit[arm] if d==depth and h==goal]
        def key(i):
            s=stats[i]
            return (-s['full'+arm],-s['full'+other],-s['pair'],-s['sumA']-s['sumB'],i)
        fav=sorted(rows,key=key)
        for i in sorted(set([min(rows)]+fav[:12])):
            sources[i].append(arm+str(depth))
        print(arm,depth,len(rows),'first',min(rows),'sensitivity',fav[0],stats[fav[0]]['full'+arm])
with open('shortlist.csv','x') as out:
    print('id,panels',file=out)
    for i,v in sorted(sources.items()):
        print(str(i)+','+'|'.join(v),file=out)
print(len(sources),'unique')
