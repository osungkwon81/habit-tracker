import csv,json,hashlib
from pathlib import Path
from collections import defaultdict
values=json.loads(Path('metrics.json').read_text())
items=values['models'];sel=values['selected']
assert len(items)==33 and len(sel)==3
totals=defaultdict(lambda:[0]*12)
previous=defaultdict(set)
with open('rounds.csv',encoding='utf-8-sig') as f:
    next(f)
    for row in csv.reader(f):
        code=row[0];r=int(row[2]);previous[code].add(r)
        for k,x in enumerate((row[-2],row[-1])):
            end=['미당첨','7등','6등','5등','4등','3등','1등'].index(x)
            for j in range(end):
                totals[(code,'full')][k*6+j]+=1
                if r>282:totals[(code,'recent')][k*6+j]+=1
for code,data in items.items():
    assert previous[code]==set(range(2,346))
    for k in ('full','recent'):
        assert totals[code,k]==data[k]['v']
        if code.startswith('H'):assert data[k]['v'][:6]==items['H'][k]['v'][:6] and data[k]['first4']==items['H'][k]['first4']
    if code not in ('A','P'):assert data['valid']==344
print('33 x 344 verified')
for code in sel:
    v=items[code]
    print(code,'recent',v['recent']['v'],'missing 1st',v['recent']['missing'],'p2 first',v['recent']['first2'],'6+ gain/loss',len(v['recent']['gain']),len(v['recent']['loss']),'bands',v['recent']['interval'])
Path('report.html').write_text(Path('report.in').read_text().replace('@DATA@',json.dumps(values,ensure_ascii=False,separators=(',',':'))))
