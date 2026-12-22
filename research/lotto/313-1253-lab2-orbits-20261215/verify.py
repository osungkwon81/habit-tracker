from distribution import *
FULL=(1<<45)-1
MASK=(1<<64)-1
def order(seed):
    value=seed^0x52494e4731323030
    row=list(range(1,46))
    for j in range(44,0,-1):
        while True:
            value=(value+0x9E3779B97F4A7C15)&MASK
            z=((value^(value>>30))*0xBF58476D1CE4E5B9)&MASK
            z=((z^(z>>27))*0x94D049BB133111EB)&MASK
            z=z^(z>>31)
            if z>=((1<<64)%(j+1)):break
        i=z%(j+1);row[i],row[j]=row[j],row[i]
    return row
def template(tag,seed):
    perm=order(seed)
    out=[]
    for l in Path(tag+'.tsv').read_text().splitlines():
        x,n=map(int,l.split())
        for i in range(n):
            z=((x>>i)|(x<<(45-i)))&FULL
            out.append(sum(1<<(perm[j]-1) for j in range(45) if (z>>j)&1))
    assert len(set(out))==len(out)==12000
    return out
def app(work,key,q):
    with (work.parent/f'raw-{key}.dat').open('rb') as f:
        f.seek(108452*q+16)
        raw=np.frombuffer(f.read(96000),dtype='<u8').tolist()
        f.seek(436,1)
        initial=np.frombuffer(f.read(12000),dtype='<u2')
    return raw,[raw[j] for j in initial]
def check(work):
    log=[['등수','설정','시드 순번','대상회차','기준회차','원본 순번','최종 10게임 중 순번','일치수','보너스 일치']]
    for p in range(13,73):
        a=load(p)
        for q,j,s,k in zip(*np.where(a['counts'][...,3:])):
            if j==1:continue
            t=int(a['draws'][q]);seed=int(a['seed'][q])
            assert seed==(0x4449524543543235+p*0x1D2BA63)^(t*1000003)
            start=1001+50*(q//50)
            key=f'{p}-{start}-{min(start+49,1253)}'
            f=work/f'select-{key}.part'
            assert sha(f)==read(f'results/locked/{key}.json')['selection']
            ids=np.fromfile(f,'<u2').reshape(-1,11,68,10)[q%50,j,s]
            if P[j]=='C':v=app(work,key,q%50)[0]
            elif P[j]=='H':
                _,v=app(work,key,q%50)
                more=template('R6',seed)
                v=list(dict.fromkeys(v+more[:15]+more[30:]+more[15:30]))[:12000]
            else:v=template(P[j],seed)
            n=0
            for slot,b in enumerate(ids):
                line={idx+1 for idx in range(45) if (v[b]>>idx)&1}
                assert len(line)==6
                matched=len(line&set(db[t-1,1:7]));has=int(db[t-1,7] in line)
                if (matched==6 and k==1) or (matched==5 and has and k==0):
                    log.append([2-k,cases[j*68+s],p,t,t-1,b+1,slot+1,matched,has]);n+=1
            assert n==a['counts'][q,j,s,3+k]
    table('상위등수-별도재검산',log)
    print('checked',len(log)-1)
    for name in ['R1-G52-3A','R3-G52-5A','H-P21','C-G52-3A']:
        for line in log[1:]:
            if line[1]==name:print(*line)
if __name__=='__main__':check(Path(sys.argv[1]))
