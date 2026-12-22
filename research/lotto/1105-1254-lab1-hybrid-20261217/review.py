from statistics_report import *
from html.parser import HTMLParser
import re
from math import isclose
class Links(HTMLParser):
    def __init__(self):super().__init__();self.all=[]
    def handle_starttag(self,t,a):
        if t=='a':self.all.append(dict(a).get('href'))
def readrows(f):
    with (root/(f+'.csv')).open(encoding='utf-8-sig') as fp:
        all=list(csv.reader(fp));assert len(set(map(len,all)))==1
        return all[1:]
for x in ['inputs.json','secondary/inputs.json','refined/inputs.json','ablation/inputs.json','ablation/control.json']:
    meta(0,x)
for seq,prefix in [(mainpanels,''),(morepanels,'추가')]:
    for p in seq:
        for d in ['runs','secondary','refined']:meta(p,f'{d}/{p}.json')
    for p in seq:
        if p in morepanels or (p-2101)%5==0:meta(p,f'ablation/{p}.json')
    h=readrows(prefix+'전체비교');assert len(h)==270
    r=readrows(prefix+'회차별');assert len(r)==150*54
    s=readrows(prefix+'단독당첨회차');assert len(s)==len(seq)*54
    t=readrows(prefix+'직전회차확률');assert len(t)==108
    group={(k,w):row for row in h for k,w in [row[:2]]}
    draws={(z[0],int(z[1])):z for z in r}
    streak={(z[0],z[1]):z for z in t}
    allvals=np.stack([np.concatenate([u['wins'] for u in [load(p),secondary(p),refined(p)]],axis=1) for p in seq])
    for index,k in enumerate(allnames):
        for label,l,r in windows:
            z=group[k,label]
            values=[draws[k,i] for i in range(1105+l,1105+r)]
            for j,q in [(5,5),(6,7),(7,8),(8,11)]:assert sum(int(v[j]) for v in values)==int(z[q])
            for j,q in [(3,13),(4,14)]:
                assert abs(sum(float(v[j]) for v in values)/(r-l)-float(z[q]))<2e-7
            if label.startswith('최근'):
                a=sum(int(o[2+windows.index((label,l,r))]) for o in s if o[1]==k)
                assert a==int(z[8])
            for j,q in [(5,6),(11,12)]:assert abs(100*int(z[j])/int(z[4])-float(z[q]))<1e-6
        for j,unit in enumerate(['자체','합산']):
            line=streak[k,unit];up=flat=down=0
            for stream in allvals[:,:,index,j]:
                for a,b in zip(stream,stream[1:]):
                    if b>a:up+=1
                    elif b==a:flat+=1
                    else:down+=1
            assert list(map(int,line[10:13]))==[up,flat,down]
    print('Tables verified',len(seq),'seeds',len(group),'periods by method',flush=True)
for name,n in [('정확확률검산',1320),('후속확률검산',300),('전회차확률검산',1800)]:
    rows=readrows(name);assert len(rows)==n
    assert len({tuple(r[:3]) for r in rows})==n
    for row in rows:
        p,i,k=row[:3]
        seq=mainpanels if int(p)<3000 else morepanels
        assert int(p) in seq and 1105<=int(i)<=1254 and k in allnames
        assert int(row[3])<int(row[5]) and int(row[4])<=int(row[5])
assert len(readrows('누적효과_15시드확인'))==162
assert len(readrows('누적대초기화'))==270
report=(root/'결과.md').read_text()
page=(root/'실험실1-확률비교.html').read_text()
links=Links();links.feed(page)
files=re.findall(r'\]\(([^)]+)\)',report)+links.all
assert all(f.startswith('https://') or (root/f).is_file() for f in files)
assert '__DATA__' not in page
for s in ['57.35727%','22.35629%','1,375','9,204','5,223','59.35%','22.20%','17.66회','9.15회','24.83회','+0.013451%p','-0.030474%p']:assert s in report,s
assert len(readrows('연속구간민감도'))==144
print('Independent enumeration checks',3420,'links',len(files),'completed',int(time.time()))
