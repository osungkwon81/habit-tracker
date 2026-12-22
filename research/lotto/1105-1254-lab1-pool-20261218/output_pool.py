from score_pool import *
def summary(part='main'):
    return read(result/(('' if part=='main' else '추가')+'요약.json'))
def reportkeys(p):
    return list(dict.fromkeys(ref+[p['selected'][k] for k in ['main','own_guarded','single','joint','up','held','high','fresh','common']]))
def compact():
    p=frozen();keys=reportkeys(p)
    out=[];raw=[];solo=[]
    for i,part in enumerate(['main','extra']):
        q=summary(part);d=q['details'];lab=['기본','추가'][i];n=q['seeds']
        suffix='추가' if i else ''
        for k in keys:
            v=d[k];y=v['bins'];a=d['W-F7-S10']
            gap=np.array(v['mean'])-np.array(a['mean'])
            out.append([lab,k,*v['mean'],*gap,v['when'],v['up'],n*149,v['held'],v['possible'],v['down'],v['same'],v['safe'],v['beats'],v['unique'],v['shared'],*[y[t]['prob'][f] for f in (0,1) for t in ['초기50','중간50','최근50']],*[y['최근'+str(w)][s] for w in (50,100,150) for s in ['p','solo','jp','h','b','j']],*y['최근150']['grades']])
        for tag in order:
            s=p['byBank'][tag]
            top=d[s['main']];common=d[s['common_equal']];z=q['raw'][tag]
            raw.append([lab,tag,s['main'],*top['mean'],top['beats'],top['bins']['최근150']['p'],top['bins']['최근150']['jp'],s['common_equal'],*common['mean'],common['bins']['최근150']['p'],common['bins']['최근150']['jp'],z['mean'],z['sd'],z['mean50'],z['mean100'],z['sdByRound'],*z['avgGrade']])
        with (result/(suffix+'단독당첨회차.csv')).open(encoding='utf-8-sig') as f:
            for row in list(csv.reader(f))[1:]:
                if row[0] in keys:solo.append([lab]+row)
    head='시드구분 방식 자체% 합산% 자체차%p 합산차%p 동시상승률% 동시상승 전환횟수 유지 유지기회 동시하락 S10동일게임 S10두값이상 S10두값초과 평균사용번호수 평균공통번호수 초기자체% 중기자체% 최근자체% 초기합산% 중기합산% 최근합산%'.split()
    for w in [50,100,150]:head+=[str(w)+'회'+t for t in '자체적중률% 단독평균 합산적중률% 자체건 단독건 합산건'.split()]
    head+=['5등','4등','3등','2등','1등']
    assert all(len(v)==len(head) for v in out)
    write('핵심비교',[head]+out)
    write('원본비교',['시드구분 원본 후보 자체% 합산% 동시개선수 자체적중률% 합산적중률% 동일압축 동일압축자체% 동일압축합산% 동일압축자체적중% 동일압축합산적중% 원본평균적중 원본표준편차 원본최근50평균 원본최근100평균 원본회차평균간표준편차 원본평균5등 원본평균4등 원본평균3등 원본평균2등 원본평균1등'.split()]+raw)
    write('단독핵심목록',['시드구분 방식 시드 최근50 최근100 최근150 자체적중 합산적중 단독당첨회차목록'.split()]+solo)
    save(result/'후보보존.json',dict(reference=ref,source=str(ep),previous=sha(ep/'검증기록.json'),choices=p['selected'],plan=sha(result/'선발확정.json'),first=sha(result/'핵심비교.csv'),seeds=groups,applied=False,window=[1105,1254]))
    print(p['counts'],keys,time.time(),flush=True)
if __name__=='__main__':
    while not (result/'추가요약.json').exists():
        if time.time()>1797596110:raise TimeoutError()
        time.sleep(5)
    compact()
