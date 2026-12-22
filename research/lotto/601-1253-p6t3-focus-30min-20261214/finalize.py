from deliver import *
def read(file):
    with (HERE/(file+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def check_tables():
    lock_data()
    for kind,count in [('core',252),('guard',27)]:
        audit=json.loads((HERE/(kind+'-audit.json')).read_text())
        assert sum(k[1] for k in audit)==10816*count
        for tag,qty,checked,h in audit:assert digest(HERE/(tag+'.npz'))==h
    assert sum(row[1] for row in json.loads((HERE/'variance-audit.json').read_text()))==10816*9
    assert (HERE/'추가전수대조.csv').exists()
    assert len(read('원본편차구간'))==30
    intro=['구간','종류','방법','실행 수','원본 평균','원본 표준편차','당첨 묶음 수','적중률 %','5등','4등','3등','2등','1등','게임당 적중률 %','공정 추첨 한 장 이상 %']
    out=[intro]
    for title in ['기본 24시드','추가 8시드','이전 321~600']:
        rows=[]
        for name in ['기본','보존','교체']:
            part=[r for r in read(name+'비교') if r[0]==title]
            if name=='보존':part=part[4:]
            for idx,r in enumerate(part):
                if name=='교체':row=[title,'한 장씩 교체',r[1],*r[2:12],r[18],r[12]]
                else:row=[title,'대조' if name=='기본' and idx<4 else name,r[1],*r[3:6],*r[7:16]]
                assert len(row)==len(intro)
                n=int(row[3])
                assert abs(int(row[6])*100/n-float(row[7]))<1e-5
                assert abs(sum(map(int,row[8:13]))*10/n-float(row[13]))<1e-5
                rows.append(row)
        assert len(rows)==308
        for i,j in [('A0B0 + M021','G3 + M021'),('A0B0 + Q','G3 + Q')]:
            a,b=[next(r for r in rows if r[2]==key) for key in [i,j]]
            assert a[6:]==b[6:]
        assert max(int(row[6]) for row in rows[4:])==1483 if title=='기본 24시드' else True
        out+=rows
        if title=='이전 321~600':continue
        for ident in ('G4','G5','G6'):
            s=next(r for r in read('추가원본') if r[:2]==[title,ident])
            for k in ['M021','Q','가중치 1500·3장']:
                row=next(r for r in rows if r[2]=='G3 + '+k)
                out.append([title,'260개 동일 확인',ident+' + '+k,row[3],s[2],s[3],*row[6:]])
    rows_csv('통합비교',out)
    print('audited tables',len(out)-1)
def finish():
    for name in ['결과.md','통합비교.csv','추가원본.csv','시드민감도.csv','원본편차구간.csv','교체구간추정.csv','전수대조.csv','추가전수대조.csv']:
        assert (HERE/name).stat().st_size>0
    proof={'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),'exploration':True,'parent':OLD.name,'parent_sha256':digest(OLD/'run-manifest.json'),'comparison_draws':[1001,1253],'files':{}}
    for p in sorted(HERE.iterdir()):
        if p.is_file():proof['files'][p.name]=digest(p)
    path=HERE/'manifest.json'
    with path.open('x') as h:json.dump(proof,h,indent=1,ensure_ascii=False)
    print('saved',len(proof['files']),digest(path),proof['time'])
if __name__=='__main__':
    if sys.argv[2]=='tables':check_tables()
    if sys.argv[2]=='finish':finish()
