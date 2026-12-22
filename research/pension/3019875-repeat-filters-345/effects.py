from display import *

def study():
    meta={};data=defaultdict(lambda:[{},{}]);events=defaultdict(set)
    for line in csv_rows('isolate.csv'):
        k,i,h,r=[line.pop(field) for field in ('id','filter','panel','round')]
        meta[k]=i
        assert r not in data[k][h]
        line['total']=line['seventh']+line['sixth']
        data[k][h][r]=line
    for e in csv_rows('isolate-first.csv'):
        events[e['id']].add((e['round'],e['offset']))
    for h,name in enumerate(('A','B')):
        for e in csv_rows(name+'.csv'):
            if e['method']==0:
                e['total']=e['seventh']+e['sixth']
                data[0][h][e['round']]=e
        for hit in csv_rows(name+'-first.csv'):
            if hit['method']==0:events[0].add((hit['round'],hit['offset']))
    assert len(meta)==4 and sorted(meta.values())==list(range(4))
    ids=[0]+sorted(meta,key=meta.get)
    def summarize(lo,hi):
        result={}
        for i in ids:
            halves=[sums(block[r] for r in range(lo,hi+1)) for block in data[i]]
            t=sums(halves)
            hits={(r,s) for r,s in events[i] if lo<=r<=hi}
            assert len(hits)==t['first'] and t['n']==(hi-lo+1)*45056
            result[i]=dict(all=t,halves=halves,firstRounds=len({r for r,s in hits}),kept=len(hits&events[0]))
        return result
    primary=summarize(157,345)
    earlier=summarize(18,156)
    full=summarize(18,345)
    split=[summarize(i,i+62) for i in (157,220,283)]
    old=read('earlier.json')['17047272']['all']
    assert all(earlier[17047272]['all'][f]==old[f] for f in ('seventh','sixth','multi','first','any'))
    for label_,subset in [('primary',primary),('early',earlier),('all',full)]:
        print(label_)
        for k in ids:
            e=subset[k];t=e['all']
            print(k,*[round(rate(t,f),4) for f in ['any','total','seventh','sixth','multi']],t['first'],e['firstRounds'],e['kept'])
    for k in ids:print(k,[pct(s[k]['all']) for s in split],[num(s[k]['all']) for s in split])
    save('effects.json',dict(primary=primary,earlier=earlier,full=full,periods=split))
    def heading(k):
        return '3019875 원본' if k==0 else f'<b>{k}</b><small>'+['반복 제한 없음','3회 이상 제외','3회 이상·3쌍 제외','1쌍·2쌍만 허용'][meta[k]]+'</small>'
    diffs=table(['조건','당첨 묶음','당첨 세트','7등만','6등 이상','동시 당첨'],[
        [heading(i)]+[f"{rate(primary[i]['all'],f)-rate(primary[ids[1]]['all'],f):+.3f}" for f in ('any','total','seventh','sixth','multi')] for i in ids[2:]])
    early={int(i):e for i,e in read('earlier.json').items()}
    lines=table(['18~156회','당첨률','당첨 세트¹','7등만¹','6등 이상¹','2세트 동시','1등 일치','두 지표 증가'],[
        ['3019875 원본' if k==0 else k,pct(e['all']),num(e['all']),num(e['all'],'seventh'),num(e['all'],'sixth'),pct(e['all'],'multi'),e['all']['first'],'예' if e['improved'] else '—'] for k,e in early.items()])
    html('effects.html','출현 간격과 반복 제한을 따로 비교하면','연금복권 720+　·　사후 탐색 17047272번의 추가 비교',f"""
    <aside>17047272번에서 반복 숫자 조건만 바꿨다. 비교 대상으로 선택한 이유는 157~345회 사후 탐색에서 선별 점수가 가장 높았기 때문이다. 아래 결과는 사후 해석용이다.</aside>
    <p>끝자리마다 최근 24회 중 마지막 출현 이후 지난 횟수를 계산한다. 그 간격과 같은 과거 간격이 많으면 추가 가중치를 줄인다. 끝에서 두 번째 자리는 과거 유사 구간을 참고한다. 첫 4세트의 끝 한 자리 한 쌍과 끝 두 자리 분산은 공통이다.</p>
    <h2>157~345회 · 첫 비교와 같은 45,056개 시드</h2>{rates(primary,ids,heading)}{units}
    <h2>반복 제한이 없을 때와의 차이</h2><p>비교 기준은 같은 출현 간격 방식을 쓰면서 반복을 제한하지 않는 17022696번이다. 모든 수치는 1,000묶음당 증감이다.</p>
    {diffs}{more('63회씩 나눈 당첨률과 세트 수',periods(split,ids,heading))}{more('원건수',raw(primary,ids,heading))}
    <h2>18~156회 · 탐색 범위보다 앞선 구간</h2>
    <p>사후 후보를 고른 157~345회와 당첨 결과가 겹치지 않는다. 이 과거 데이터는 모델 통계와 기존 실험에 이미 쓰였으므로 미사용 미래 검증으로 보기는 어렵다.</p>
    {rates(earlier,ids,heading)}{more('사후 후보 12개의 앞선 구간 성적',lines)}
    <h2>18~345회 · 328회 합계</h2>{rates(full,ids,heading)}{more('328회의 원건수',raw(full,ids,heading))}
    """)
if __name__=='__main__':study()
