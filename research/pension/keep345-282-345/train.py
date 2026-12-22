import csv, datetime, gzip, hashlib, json, struct, subprocess, sys
from pathlib import Path
from prepare import sha
arms=(3,4,5)
labels='765431'
names=[p+g for p in 'pf' for g in labels]
points=(0,0,0,1,3,6,10)
columns=['id','family',*names,'blocks','score','min4','pairscore','full','later']
packet=struct.Struct('=1261I')
late=struct.Struct('=253I')
serial=struct.Struct('=I')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(s):return hashlib.sha256(s).hexdigest()
def load(name):return json.loads(Path(name).read_text())
def save(name,data):
    with open(name,'x') as f:json.dump(data,f,ensure_ascii=False,indent=2)
def rank(v):
    return v['f1'],v['blocks'],v['score']+2*v['min4'],v['p1'],v['pairscore'],-v['id']
def vector(row,p='f'):return [row[p+g] for g in labels]
def exact(v):return [a-b for a,b in zip(v,v[1:]+[0])]
def offer(top,row):
    for key in ('control' if row['family']==99 else 'model','family'+str(row['family'])):
        if key not in top or rank(row)>rank(top[key]):
            top[key]=row
def prior(tmp,stage,n):
    with gzip.open(tmp/f'{stage}{n}.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            yield {k:(v if k in ('full','later') else int(v)) for k,v in row.items()}
def training_data(n):
    ds=load('inputs.json')
    for path in ['past.dat',f'tail{n}.dat']:assert sha(path)==ds[path]
    hist={int(i):int(y) for i,y in (s.split() for s in Path('past.dat').read_text().splitlines())}
    assert set(hist)==set(range(1,283))
    pos=[];fixed=[0]*12
    for line in Path(f'tail{n}.dat').read_text().splitlines():
        r,*t=map(int,line.split())
        if r>282:break
        for k,x in enumerate(t):
            diff=x-hist[r]
            for j in range(3):
                if diff%10**(j+1)==0:
                    fixed[6+j]+=1;fixed[j]+=int(k<2)
            if diff%1000==0:pos.append((4*(r-31)+k,(r-31)//63,hist[r],k<2))
    assert len(pos)==8 and fixed[0]==66 and fixed[2]==5 and fixed[6:9]==[139,23,8]
    return pos,fixed
def train(stage,tmp,n):
    earlier=stage=='learned'
    pos,constant=training_data(n)
    settings=Path(f'{stage}{n}.lst')
    top={};seen=set();discarded=kept=0
    if earlier:
        top=load(f'fixed{n}.json')['top']
        seen={r['full'] for r in prior(tmp,'fixed',n)}
    start=utc()
    out=tmp/f'{stage}{n}.sealed'
    training=tmp/f'{stage}{n}.csv.gz'
    with settings.open() as file,out.open('xb') as archive,gzip.open(training,'xt',compresslevel=1) as log, \
            subprocess.Popen([str(tmp/'issue'),str(n),str(settings)],stdout=subprocess.PIPE,bufsize=1<<19) as proc:
        write=csv.writer(log).writerow;write(columns)
        for line in file:
            ident,family=map(int,line.split(maxsplit=2)[:2])
            raw=proc.stdout.read(packet.size)
            assert len(raw)==packet.size and serial.unpack_from(raw)[0]==ident
            full=digest(raw[4:])
            if full in seen:discarded+=1;continue
            seen.add(full);kept+=1
            test=raw[:4]+raw[-1008:]
            archive.write(test)
            hits=constant.copy();block=[0]*4;first=pairscore=0
            for ix,b,y,pair in pos:
                d=serial.unpack_from(raw,4+4*ix)[0]-y
                assert d%1000==0
                level=3 if d%10000 else 4 if d%100000 else 5 if d else 6
                block[b]+=points[level]
                if level==6:first|=1<<b
                if pair:pairscore+=points[level]
                for j in range(3,level):
                    hits[j+6]+=1
                    if pair:hits[j]+=1
            vals=[ident,family,*hits,bin(first).count('1'),sum(block),min(block),pairscore,full,digest(test)]
            write(vals);offer(top,dict(zip(columns,vals)))
        assert not proc.stdout.read(1) and proc.wait()==0
    save(f'{stage}{n}.json',dict(start=start,end=utc(),stage=stage,arm=n,kept=kept,duplicates=discarded,
        settings=sha(settings),training=sha(training),archive=sha(out),top=top))
    print(stage,n,kept,discarded,top['model']['id'],vector(top['model']),vector(top['model'],'p'),flush=True)
if __name__=='__main__':
    for n in arms:train(sys.argv[1],Path(sys.argv[2]),n)
