from confirm import *
from report import anchor
def read(n):
    with (HERE/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def cross(name):
    p=anchor()
    d=read(name+'-전체');assert len(d)==506 and [a[1] for a in d[2:]]==names
    for row in d:
        assert abs(100*int(row[6])/int(row[5])-float(row[7]))<1e-8
        assert abs(sum(map(int,row[8:13]))*10/int(row[5])-float(row[13]))<1e-8
        if row[2]=='비교':continue
        assert all(int(j)<=int(k) for j,k in zip(row[8:13],row[14:19]))
        assert int(row[6])<=int(row[20])<=int(row[5]) and int(row[18])<=int(row[22])
    prev={'main':'기본 24시드','second':'추가 8시드','early':'이전 321~600'}[name]
    with (PARENT/'보존비교.csv').open(encoding='utf-8-sig') as f:
        old={r[1]:r for r in csv.reader(f) if r[0]==prev}
    for row in d[:3]:
        k=row[1] if row[1]!='T3' else 'G3 + 가중치 1500·3장'
        original=old[k]
        assert original[3]==row[5] and original[7]==row[6] and original[9:14]==row[8:13]
    return d
def analyze():
    p=anchor()
    rowsAll=[];rare=[];pick=[]
    roles=defaultdict(list)
    for k,v in zip(p['locked'],['사전 1등 잔존','사전 당첨률','사전 절충']):roles[names[k]].append(v)
    if p['survivors']:roles[names[p['survivors'][0]]].append('기본 구간 후보 1등 잔존 중 적중률 1위')
    roles[names[p['post']]].append('기본 구간 전체 적중률 1위')
    ranks=['현행 균형형','앱 균등 자동',*p['labels']]
    for name in ['main','second','early']:
        d=cross(name)
        if name=='main':
            pool=d[4:412]
            for scope,cases in [('전체',pool),('개별',pool[:288]),('묶음',pool[288:360]),('분산',pool[360:])]:
                cat=[v for v in cases if int(v[18])>0]
                thresholds=[int(d[0][6]),int(d[2][6])]
                print(scope,len(cases),'1st',len(cat),'beat app, T3, both with first',*[sum(int(v[6])>b for v in cases) for b in thresholds],sum(int(v[6])>max(thresholds) for v in cat))
                print('max finalist count per grade',np.max(np.array([v[8:13] for v in cases],int),axis=0))
        for row in d:
            if row[1] in ranks:pick.append([row[0],row[1],' / '.join(roles[row[1]]) or '비교',*row[5:13],row[19],row[18],row[22],row[23]])
            if row[1] in [names[k] for k in p['survivors']]:rare.append([row[0],row[1],*row[3:13],row[18]])
        if name=='main':
            for row in sorted([v for v in d[4:412] if int(v[18])],key=lambda v:-int(v[6]))[:5]:
                print('joint',row[1],row[3],row[4],row[6],row[8:13],row[18])
    for row in read('새24시드'):
        pick.append(['새 24시드',row[0],' / '.join(roles[row[0]]) or '비교',*row[1:9],row[9],row[10],row[12],row[13]])
    assert len(pick)==4*len(ranks)
    for section in ['기본','추가','새시드']:
        q=read(section+'-시드별')
        for model in ranks:
            r=[v for v in q if v[1]==model]
            expect=next(v for v in pick if v[1]==model and v[0]=={'기본':'기본 24시드','추가':'추가 8시드','새시드':'새 24시드'}[section])
            assert len(r)*253==int(expect[3]) and sum(int(v[3]) for v in r)==int(expect[4])
            assert [sum(int(v[j]) for v in r) for j in range(5,10)]==list(map(int,expect[6:11]))
    rows('비교요약',[['구간','ID','구분','묶음수','적중묶음','적중률%','5등','4등','3등','2등','1등','후보 적중 평균','후보 1등','원본 1등','이론 적중률%'],*pick])
    rows('기본구간1등생존',[['구간','ID','점수','선정','묶음수','적중묶음','적중률%','5등','4등','3등','2등','1등','후보 1등'],*rare])
def manifest():
    report=json.loads((HERE/'check-report.json').read_text())
    n=0
    for k,h,size in report['summary']:
        assert digest(HERE/k)==h
        n+=int(size)
    assert n==10816*504+6072*len(anchor()['check'])
    assert len(read('비교요약'))==4*(2+len(anchor()['check']))
    assert len(json.loads((HERE/'extra-pools.json').read_text()))==24
    assert len(json.loads((HERE/'replay-proof.json').read_text()))==40
    for file in ['freeze.json','selection-lock.json','primary-lock.json','sensitivity-lock.json']:
        obj=json.loads((HERE/file).read_text())
        for k,v in (obj['files'] if 'files' in obj else obj['sources']).items():assert digest(HERE/k)==v
    for k in ['main','second','early']:cross(k)
    import re
    doc=(HERE/'결과.md').read_text()
    for k in re.findall(r'\]\(([^)]+)\)',doc):assert (HERE/k).is_file()
    proof={p.name:digest(p) for p in sorted(HERE.iterdir()) if p.is_file()}
    put('manifest.json',dict(time=now(),mappings=n,previous=digest(PARENT/'manifest.json'),generation='G6',compression=[1500,3,6],exploratory=True,files=proof))
    print(n,'verified',len(proof),'files',now())
if __name__=='__main__':
    if sys.argv[2]=='assemble':analyze()
    if sys.argv[2]=='finish':manifest()
