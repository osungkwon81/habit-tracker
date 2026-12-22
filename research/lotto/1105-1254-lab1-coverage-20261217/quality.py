from analyse import *
from fit import inputs
root=Path('결과')
result=read(root/'summary.json')
seq=result['seq'];n=len(seq);keys=names+['G-fit','K-fit']
area_main=np.stack([area(i) for i in seq])
area_fit=np.stack([np.stack([inputs(i)['a'],inputs(i)['j']],axis=-1).reshape(150,4) for i in seq])
areas=np.concatenate((area_main,area_fit),axis=-1)
assert areas.shape==(n,150,145)
assert np.array_equal(areas[:,:,1+69*2],areas[:,:,1+70*2])
assert (areas[:,:,1+71*2]==1875065).all()
assert np.all(np.diff(areas[:,:,1+69*2],axis=1)>=0)
scored={int(a):int(b) for a,b,_ in [s.split() for s in Path('audit.log').read_text().splitlines()]}
assert sorted(scored)==seq and all(x==150*72*10 for x in scored.values())
assert set(int(x.stem) for x in Path('fixed').glob('*.tsv'))==set(seq+list(range(2001,2017)))
assert set(int(x.stem) for x in Path('aggregate').glob('*.npz'))==set(seq+list(range(2001,2017)))
assert not list(Path('scratch').glob('*.tmp'))
mat=[['방식','묶음단위','처음%','끝%','변화%p','시드당 증가 횟수','시드당 정체 횟수','시드당 감소 횟수','매회 증가 시드 수','비감소 시드 수','첫 50회%','중간 50회%','최근 50회%','세 구간 연속 상승','기존 대비 최근 50회%p','기존 대비 150회%p']]
report={}
for j,k in enumerate(keys):
    if j<2:continue
    report[k]={}
    for idx,label in [(1,'자체'),(2,'합산')]:
        v=areas[:,:,idx+2*j];base=areas[:,:,idx+4]
        d=np.diff(v,axis=1)
        h=v.reshape(n,3,50).mean((0,2))/81450.6
        yes=int((d>0).all(1).sum());weak=int((d>=0).all(1).sum())
        start=v[:,0].mean()/81450.6;end=v[:,-1].mean()/81450.6
        up,flat,down=[x.sum()/n for x in [d>0,d==0,d<0]]
        mat.append([k,label,*[round(x,8) for x in [start,end,end-start,up,flat,down]],yes,weak,*fmt(h,7),int(increasing(h)),round((v-base)[:,-50:].mean()/81450.6,6),round((v-base).mean()/81450.6,6)])
        report[k][label]=dict(start=start,end=end,up=up,flat=flat,down=down,yes=yes,weak=weak,h=h,progress=bool(increasing(h)),mean=v.mean()/81450.6)
        assert np.isclose(v.mean()/81450.6,result['details']['최근150']['rows'][k]['ownarea' if idx==1 else 'area'])
csvout(root/'당첨범위검산.csv',mat)
save(root/'coverage.json',report)
print('strict',[[k for k in report if report[k][lab]['yes']==n] for lab in ('자체','합산')])
print('non-decreasing',[[k for k in report if report[k][lab]['weak']==n] for lab in ('자체','합산')])
print('all three metrics by 50', [k for k,x in report.items() if x['자체']['progress'] and x['합산']['progress'] and result['profiles'][k]['qualified']])
print('passing observed & 10 rising in bands',[k for k,x in report.items() if x['자체']['progress'] and result['profiles'][k]['qualified']])
with (root/'전체비교.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.reader(f))[1:]
assert len(rows)==350
for row in rows:
    k,w=row[:2]
    assert int(row[12])==int(row[5])-int(row[8])+int(row[9])
    if w=='최근150':
        assert int(row[6])==result['details'][w]['rows'][k]['hit']
        assert int(row[9])==result['details'][w]['rows'][k]['solo']
        assert int(row[16])+int(row[17])+int(row[18])==150
        assert [int(x) for x in row[19:24]]==result['details'][w]['rows'][k]['grade']
with (root/'단독적중회차.csv').open(encoding='utf-8-sig') as f:
    solo=list(csv.reader(f))[1:]
assert len(solo)==70*n
for row in solo:
    assert len(row[4].split())==int(row[3]) and int(row[5])==150-int(row[2])+int(row[3])
for k in report:
    assert sum(int(row[3]) for row in solo if row[1]==k)==result['details']['최근150']['rows'][k]['solo']
with (root/'시드별검산.csv').open('x',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['패널','채점 대조 게임 수','입력 SHA-256','첫 10게임 SHA-256','과거 성적 SHA-256','당첨 범위 SHA-256','보조 후보 SHA-256'])
    for p in seq:
        w.writerow([p,scored[p],*[sha(filename) for filename in [f'fixed/{p}.tsv',f'chosen/{p}.bin',f'aggregate/{p}.npz',f'area/{p}.dat',f'fit/{p}.bin']]])
print(n,'panels',sum(scored.values()),'ticket grades cross-checked')
