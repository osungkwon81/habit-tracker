from pathlib import Path
import array,hashlib,subprocess,struct,sys,datetime,csv,json,collections,gzip
from inputs import sha,level
from specs import alpha
BASE=810000000
GRADES=(7,6,5,4,3,1)
METRIC=[f'{arm}{g}' for arm in ('p','f') for g in GRADES]
HEAD="id family trio digest".split()+METRIC+"up2 down2 keep2 add2 lose2 up4 down4 keep4 add4 lose4 edits".split()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(name):
    with (gzip.open(name,'rt') if name.endswith('.gz') else open(name)) as f:
        for r in csv.DictReader(f):
            yield {k:(int(v) if k!='digest' else v) for k,v in r.items()}
def specs(name):
    for line in Path(name).read_text().splitlines():
        *values,bits=line.split()
        yield [*map(int,values),bits]
def triple(row):
    _,f,a,b,c,d,e,s=row
    def seen(ops):
        flags=0
        for t in ops:
            if t<=3:flags|=[0,1,2,4][t]
            elif t in (10,20):flags|=3
            elif t in (11,21):flags|=5
            elif t in (12,22):flags|=6
            else:flags=7
        return flags==7
    if s!='-':return int(seen([alpha.index(v) for v in s]))
    if f==7:return int(seen([b]) or a in (13,14,18,19,20) or a>=31)
    if f==8:return int(seen([a,b]))
    if f==15:return int(c>=3 or a in (13,14,18,19,20) or a>=31)
    return 1
def prepare(name):
    features=[list(map(int,l.split())) for l in Path(name+'.dat').read_text().splitlines()]
    labels=[list(map(int,l.split())) for l in Path(name+'-truth.dat').read_text().splitlines()]
    assert len(features)==len(labels)
    events=[]
    for n,((r,prev,*arms),(r2,g,y)) in enumerate(zip(features,labels)):
        assert r==r2
        if n:assert prev==labels[n-1][2]
        slots=[k for k in range(4) if arms[k]%10==y%10]
        assert len(slots)<=1
        if slots:
            k=slots[0]
            assert all(v%10==y%10 for v in arms[k::4])
            events.append((4*n+k,y,level(arms[k],y),k<2))
    return features,labels,events
def strict(b,m):
    return m[0]==b[0] and all(x>y for x,y in zip(m[1:],b[1:]))
def individual(m):return [i-j for i,j in zip(m,m[1:]+[0])]
def vals(row,j='f'):return [row[j+str(x)] for x in GRADES]
def key(r,base):
    f=vals(r);p=vals(r,'p');b=vals(base);a=vals(base,'p')
    strict4=strict(b,f)
    tier=0 if not strict4 else 3 if strict(a,p) else 2 if all(x>=y for x,y in zip(p,a)) else 1
    return (-tier,r['lose4'],*[-n for n in reversed(f[1:])],r['down4'],r['edits'],r['id'])
def metrics(row,h,path,events,original):
    one=[0]*7;four=[0]*7;cnt=[0]*10
    for j,y,z,pair in events:
        v=path[j]
        l=1 if v%100!=y%100 else 2 if v%1000!=y%1000 else 3 if v%10000!=y%10000 else 4 if v%100000!=y%100000 else 5 if v!=y else 6
        four[l]+=1
        if pair:one[l]+=1
        if l==z and z!=6:continue
        ix=2 if l==z else (3 if l==6 else 0) if l>z else (4 if z==6 else 1)
        if pair:cnt[ix]+=1
        cnt[5+ix]+=1
        if ix==3:
            cnt[5]+=1
            if pair:cnt[0]+=1
        if ix==4:
            cnt[6]+=1
            if pair:cnt[1]+=1
    for t in (one,four):
        for v in range(5,0,-1):t[v]+=t[v+1]
    edits=sum(i!=j for i,j in zip(path,original))
    return dict(zip(HEAD,[row[0],row[1],triple(row),h,*one[1:],*four[1:],*cnt,edits]))
def run(stage,which,binary,train=None,take=None,locked=None):
    a,truth,events=prepare(stage)
    original=[v for r in a for v in r[2:6]]
    raw=[r[2:] for r in a]
    count=0;seen=set();base=None;top={}
    table=[]
    with gzip.open(stage+'-'+which+'.csv.gz','xt',compresslevel=4) as out:
        wr=csv.DictWriter(out,fieldnames=HEAD,lineterminator='\n');wr.writeheader()
        buf=4*(4*len(a)+1)
        with subprocess.Popen([binary,stage,which+'.lst'],stdout=subprocess.PIPE,bufsize=1<<20) as proc:
            for recipe in specs(which+'.lst'):
                binary_data=proc.stdout.read(buf);assert len(binary_data)==buf
                i=struct.unpack_from('<I',binary_data)[0];assert i==recipe[0]
                values=binary_data[4:]
                h=hashlib.sha256(values).hexdigest()
                path=memoryview(values).cast('I')
                if recipe[1]==0:
                    assert all(list(path[4*k:4*k+4])==r[4*recipe[0]%16:4*recipe[0]%16+4] for k,r in enumerate(raw))
                r=metrics(recipe,h,path,events,original)
                if len(table)==0 and which=='fixed':base=r
                seen.add(h);count+=1
                wr.writerow(r)
                if stage=='later':
                    assert locked is not None
                    outcome=take(r,train[i],path,recipe)
                    if outcome:locked[i]=list(path)
                table.append(r)
            assert proc.stdout.read(1)==b'' and proc.wait()==0
    print(stage,which,count,'unique',len(seen),utc(),flush=True)
    return table
def train(which,binary):
    meta=json.loads(Path('input.json').read_text())
    assert meta['train']==sha('train.dat') and meta['labels']==sha('train-truth.dat')
    rows=run('train',which,binary)
    base=rows[0] if which=='fixed' else next(read('train-fixed.csv.gz'))
    eligible=[v for v in rows if v['trio'] and v['family']]
    leader=min(eligible,key=lambda r:key(r,base))
    print('Using all three',len(eligible),'Best at 282',leader,flush=True)
    with open('fitted-'+which+'.json','x') as f:
        json.dump(dict(utc=utc(),hashes={p:sha(p) for p in ['train.dat','train-truth.dat','responses.bin','issue.cpp','mix.hpp','scoring.py',which+'.lst','train-'+which+'.csv.gz']},executable=sha(binary)),f,indent=2)
if __name__=='__main__':
    train('fixed',sys.argv[1])
