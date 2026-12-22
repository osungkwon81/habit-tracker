from pathlib import Path
from prepare import sha256,hashfile,grade
import sys,subprocess,struct,datetime,json,csv,gzip
from collections import Counter
BLOCKS=('fixed','free','trained')
grades='765431'
fields=[a+t for a in 'pf' for t in grades]
SCORES=[0,0,1,3,6,10,20]
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def profile(r):return 'control' if r['family']==0 else 'independent' if 29<=r['family']<=32 else 'random' if r['family']==33 else 'same'
def read(p):
    with gzip.open(p,'rt') as file:
        for r in csv.DictReader(file):
            yield {k:v if k in ['digest','forward'] else int(v) for k,v in r.items()}
def values(r,a='f'):return [r[a+g] for g in grades]
def exact(v):return [x-y for x,y in zip(v,v[1:]+[0])]
def tier(r):
    z=values(r);p=values(r,'p')
    h=[-r['total']-2*r['low'],*[-i for i in z[1:][::-1]],-r['early'],r['id']]
    if profile(r) in ('independent','random'):h.insert(0,-r['f7']-2*r['min7'])
    return h
def train(block,directory):
    directory=Path(directory)
    exe=directory/('free' if block=='free' else 'fixed')
    outfile=directory/(block+'.sealed')
    scores='prior-'+block+'.csv.gz'
    table=block+'.lst'
    history={int(t[0]):int(t[1]) for t in [x.split() for x in Path('past.dat').read_text().splitlines()]}
    assert set(history)==set(range(1,283))
    endings={int(t[0]):list(map(int,t[1:])) for t in [x.split() for x in Path('units.dat').read_text().splitlines()]} if block!='free' else {}
    trainrows=[]
    for r in range(31,283):
        y=history[r]
        slots=range(4) if block=='free' else [j for j,u in enumerate(endings[r]) if u==y%10]
        trainrows.extend((4*(r-31)+j,(r-31)//63,y,j<2) for j in slots)
    seq=0;ratio=Counter();all_seen=set()
    lengths=4*1261
    diag={}
    if block=='trained':
        with open('retained.csv') as fs:
            for r in csv.DictReader(fs):diag[int(r['id'])]=[int(r[k]) for k in ['train','minimum','first2']]
    with open(table) as cmds,subprocess.Popen([str(exe),table],stdout=subprocess.PIPE,bufsize=1<<20) as process,gzip.open(scores,'xt',compresslevel=3) as out,outfile.open('xb') as temp:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['id','family','kind','digest','forward','early','total','low','min7',*fields,*['pts'+str(i) for i in range(4)]])
        for line in cmds:
            idx,family,_,kind,*rest=map(int,line.split())
            raw=process.stdout.read(lengths)
            assert len(raw)==lengths and struct.unpack_from('<I',raw)[0]==idx
            seq+=1;ratio[family]+=1
            forward=raw[-1008:]
            temp.write(raw[:4]+forward)
            digest=sha256(raw[4:]).hexdigest();after=sha256(forward).hexdigest()
            all_seen.add(digest)
            path=memoryview(raw)[4:].cast('I')
            folds=[0]*4;f7=[0]*4;early=0;short=[0]*7;full=[0]*7
            for i,b,y,pair in trainrows:
                x=path[i]
                if block=='free' and (x-y)%10:continue
                a=abs(x-y)
                g=1 if a%100 else 2 if a%1000 else 3 if a%10000 else 4 if a%100000 else 5 if a else 6
                full[g]+=1;folds[b]+=SCORES[g];f7[b]+=1
                if pair:short[g]+=1;early+=SCORES[g]
            for row in (short,full):
                for j in range(5,0,-1):row[j]+=row[j+1]
            assert full[1]==sum(f7) and full[1]<=252
            if block=='trained':assert diag[idx]==[sum(folds),min(folds),early]
            w.writerow([idx,family,kind,digest,after,early,sum(folds),min(folds),min(f7),*short[1:],*full[1:],*folds])
        assert process.stdout.read(1)==b'' and process.wait()==0
    config=dict(created=now(),block=block,total=seq,distinct=len(all_seen),items=ratio,forecasts=hashfile(outfile),exe=hashfile(exe),
                files={p:hashfile(p) for p in [table,scores,'pool.py','past.dat','core.hpp','free.cpp' if block=='free' else 'fixed.cpp']+([] if block=='free' else ['signals.bin','units.dat'])})
    with open('prior-'+block+'.json','x') as f:json.dump(config,f,indent=2)
    print(block,'count',seq,'unique',len(all_seen),config['created'],flush=True)
if __name__=='__main__':train(sys.argv[1],sys.argv[2])
