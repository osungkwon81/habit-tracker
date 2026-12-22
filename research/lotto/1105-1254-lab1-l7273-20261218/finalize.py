from rank import *
import csv
def main():
    z=read(result/'선발확정.json')
    recap=[]
    solo=[]
    details=read(result/'공통추첨/조합별.json')
    full=0;independent=0
    for part,prefix0,seq in [('main','',groups[0]),('extra','추가',groups[1])]:
        first=read(result/f'전수검산/{part}.json')
        for rec in first['checked']:
            assert rec['sha']==sha(result/f"전수검산/{rec['p']}.csv")
        second=read(result/f'추가검산/{part}.json')
        assert len(first['checked'])==len(seq) and second['direct']+second['sameAsPrior']==600*len(seq)
        independent+=first['count']+second['direct']
        check=read(result/(prefix0+'전체선발검산.json'))
        assert check['sets']==z['counts']['total']+5 and check['source']==sha('allcheck.cpp')
        assert check['count']==sum(read(result/f'설정별검산/{p}.json')['distinct'] for p in seq)
        full+=check['count']
        prior=read(result/(prefix0+'요약.json'))['data']
        extra=read(result/(prefix0+'보조후보단독.json'))
        byseed=read(result/(prefix0+'단독.json'))
        for key in extra:
            if key in byseed:assert byseed[key]==extra[key]
            byseed[key]=extra[key]
        selected=codes+list(dict.fromkeys([z['chosen']['main'],'E-P7-21',read(result/'관측참고.json')['top'],*z['chosen'].values(),*extra]))
        for k in selected:
            d=prior[k];b=d['bins'];ids=byseed[k]
            for v in [50,100,150]:
                assert sum(sum(t>=1255-v for t in rows) for rows in ids.values())==b[f'최근{v}']['b']
            for seed,items in ids.items():
                solo.append(['주 실험' if part=='main' else '추가 점검',k,seed,*[sum(t>=1255-w for t in items) for w in [50,100,150]],' '.join(map(str,items))])
            row=['주 실험' if part=='main' else '추가 점검',k,*d['mean'],d['up'],d['when'],d['down'],d['downrate'],d['big'],d['carry'],d['possible'],d['peak'],d['u']]
            for field in ['p','solo','jp']:
                row += [b[f'최근{t}'][field] for t in [50,100,150]]
            recap.append(row+b['최근150']['grades'])
    header=['시드구분','방식','자체계산%','합산계산%','동시상승','동시상승률%','동시하락','동시하락률%','0.01%p동시상승','다음에도유지','유지비교대상','최장연속상승','L72원형보존장수']
    for label in ['자체적중률%','단독평균회','합산적중률%']:
        header += [str(t)+'회_'+label for t in [50,100,150]]
    header+=[str(t)+'등' for t in [5,4,3,2,1]]
    assert all(len(q)==len(header) for q in recap)
    write('핵심비교',[header]+recap)
    write('단독회차통합',[['시드구분','방식','시드','50회','100회','150회','단독 당첨 회차']]+solo)
    diag=read(result/'교체검사/main.json')['summary'];orig0=read(result/'요약.json')['data']
    assert len(list((result/'공통추첨').glob('*.bin')))==150
    notes=['','## 같은 추첨에 두 방식을 함께 놓았을 때','',
        'L72와 비교 후보가 서로 다른 추첨 결과에서 당첨되는 경우를 세었다. 두 묶음에서 어느 쪽이든 맞히는 범위를 계산한 뒤 각 묶음의 적중 범위를 뺐다. 추가는 L72가 빗나가고 후보가 맞는 경우, 소실은 그 반대다. 주 시드 71개, 회차 150개의 평균이며 모두 30게임 합산 기준이다.','',
        '| 방식 | 새로 적중 | 기존 적중 소실 | 순차이 |','| --- | ---: | ---: | ---: |']
    for k in ['L73','E-P7-02','E-P7-21','E-P7-20','A-P8-14']:
        pos,neg=diag[k]['prob'][2:]
        assert abs(pos-neg-(orig0[k]['mean'][1]-orig0['L72']['mean'][1]))<1e-8
        notes.append(f'| {k} | {pos:.5f}% | {neg:.5f}% | {pos-neg:+.5f}%p |')
    notes+=['','### 같은 150회 묶음을 고정한 재추첨 계산','',
        '회차마다 이미 만든 추천을 고정하고, 같은 회차에는 71개 시드 모두 같은 당첨번호를 적용했다. 가능한 모든 본번호에서 후보와 L72가 적중하는 시드 수 차이의 분포를 구하고, 각 회차의 추첨이 독립이라고 가정하여 150회의 분포를 합성했다. 새로운 당첨 이력이 들어오면 이후 추천도 달라지므로 이 수치는 고정 묶음의 차이를 해석하는 참고값이다. 과거 적중률과 별개다.','',
        '| 방식 | 합산 적중 수 증가 | 동률 | 감소 | 차이의 중앙 95% 범위 |','| --- | ---: | ---: | ---: | ---: |']
    for k,p in details['main'].items():
        assert abs(p['expect']-(orig0[k]['mean'][1]-orig0['L72']['mean'][1]))<1e-8
        assert abs(p['better']+p['equal']+p['worse']-1)<1e-8
        notes.append(f"| {k} | {p['better']*100:.2f}% | {p['equal']*100:.2f}% | {p['worse']*100:.2f}% | {p['interval'][0]:+.3f} ~ {p['interval'][1]:+.3f}%p |")
    notes+=['','## 검산','',f"주 실험과 추가 점검에서 같은 시드·회차 안의 중복을 제거한 {full:,}개 선발 묶음의 자체·합산 범위를 다시 계산했다. 설정별 과거 50·100·150회의 등수와 자체·단독·합산 적중도 일치했다. 이 중 주요 방식 {independent:,}개 묶음은 각 게임의 당첨 결과를 직접 표시하여 별도로 확인했다. 1151회 시드 2139처럼 L2·L72·L73의 선정 게임이 동일한 경우도 포함했다.",'',
        '[핵심 비교](핵심비교.csv) · [시드별 단독 회차 통합](단독회차통합.csv) · [교체 시 득실](교체시득실.csv) · [추가 점검](추가기간별비교.csv)']
    assert '## 검산' not in (result/'결과.md').read_text()
    with (result/'결과.md').open('a') as fp:fp.write('\n'.join(notes)+'\n')
    print('verified',full,independent,'comparison',len(recap),'solo',len(solo),int(time.time()))
if __name__=='__main__':main()
