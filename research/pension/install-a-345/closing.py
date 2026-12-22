from input import *
from metrics import original
from statistics import mean
from collections import Counter
from panels import dist
import sys
def negative(final):
    steps=rows('negative-progress.csv')
    n=int(steps[-1]['blocks'])
    assert n>32
    audit=rows('negative-first.csv')
    assert len(audit)==128
    votes={int(r['mode']):[int(r['set'+str(k)]) for k in range(1,5)] for r in rows('votes-first.csv') if int(r['round'])==283}
    actual=[int(x) for x in original()[283]]
    for row in audit:
        vals=[int(row['s'+str(k)]) for k in range(1,5)]
        if row['mode']=='0':assert vals==actual
        if row['block']=='0' and row['mode'] in ('1','2'):
            assert vals==votes[0 if row['mode']=='1' else 3]
    hist=[[Counter() for j in range(12)] for i in range(4)]
    diff=[[Counter() for j in range(12)] for i in range(4)]
    allowed=0
    with open('negative.csv') as f:
        next(f)
        for i in range(n):
            for j in range(4):
                block,m,ok,*v=map(int,next(f).split(','))
                assert block==i and m==j and len(v)==12
                if j==0:base=v;allowed+=ok
                assert v[:6]==sorted(v[:6],reverse=True) and v[6:]==sorted(v[6:],reverse=True)
                assert all(0<=x<=y<=63 for x,y in zip(v[:6],v[6:]))
                for a,t in enumerate(v):hist[m][a][t]+=1;diff[m][a][t-base[a]]+=1
        if final:assert f.read()==''
    scores=[[dist(b) for b in h] for h in hist]
    counts=[[sum(x*c for x,c in b.items()) for b in h] for h in hist]
    print('virtual',n,'blocks',n*63,'draws',allowed,'pass on original spacing rule')
    for j in range(4):
        print(j,'p7+,p6+,p1,f7+,f6+,f1',[(counts[j][i],round(100*counts[j][i]/(n*63),5)) for i in [0,1,5,6,7,11]])
    return dict(blocks=n,draws=63*n,split=2*n,passed=allowed,means=scores,counts=counts,
        differentials=[[dist(cell) for cell in h] for h in diff],time=utc())
def put(contents,final):
    with open('report.html' if final else Path(sys.argv[2])/'preview.html','x') as f:f.write(contents)
def render(future,final):
    tables=read('tables.json')
    for k,file in [('panels','panels.json'),('firstCheck','review1-panels.json'),('votes','vote-stats.json'),('retail','retail-stats.json')]:
        tables[k]=read(file)
    tables['virtual']=future
    contents=Path('template.html.in').read_text().replace('<section id="explore">',Path('extensions.html').read_text()+'\n<section id="explore">')
    contents=contents.replace('4차 · 별도 확인','4차 · 새로운 무작위 추첨 63회씩 반복')
    code='\n'.join(Path(f).read_text() for f in ['extensions.js','negative.js','view.js'])
    contents=contents.replace('__DATA__',json.dumps(tables,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('/* VIEW */',code)
    assert '/* VIEW */' not in contents and '__DATA__' not in contents
    put(contents,final)
def validate():
    proof=read('inputs.json')
    proof.update(read('isolation.json')['sources'])
    assert all(sha(p)==v for p,v in proof.items())
    assert len(rows('comparison.csv'))==112 and len(rows('issue-check.csv'))==344
    assert len(rows('split.csv'))==344 and len(rows('replacement.csv'))==344*(2+4)*3
    assert read('core.json')['stats']['A']==read('core.json')['stats']['split']
    assert read('retail-stats.json')['result']['onlyA']['4']['one']['sameTiming']==1
    assert read('vote-stats.json')['checked']==read('panels.json')['n']//9
    print('Inputs, split, totals, reporting rows checked')
if __name__=='__main__':
    final=sys.argv[1]=='final'
    validate()
    v=negative(final)
    if final:save('negative-stats.json',v)
    render(v,final)
