from metrics10 import *
import csv
families=['첫 장 순위 변경','상·중·하 배분','중복 번호 억제','260개 후보를 가상 추첨에 사용','과거 추첨 대비','합성 추첨 대비','앞 5장 고정','여러 시작점 비교','기존 점수 반영','상위 등수 겹침 고려','10개 순위 구간 순회','후보 내 출현 빈도','번호 구성의 독립성','최근 흐름','일부 교체','시작점 변경 후 교체']
def describe(i):
    fixed={0:('기준','B032'),257:('정확한 확률 비교','한 장 교체'),258:('정확한 확률 비교','최대 8번 교체'),259:('정확한 확률 비교','앞 5장 고정 후 뒤 5장 교체'),260:('정확한 확률 비교','여러 시작점과 한 장씩 교체를 조합'),
           261:('대조','같은 260개에서 균등 무작위 10장'),262:('대조','현행 앱 균형형'),263:('대조','앱 자동')}
    if i in fixed:return fixed[i]
    f,v=divmod(i-1,16)
    k,s=divmod(v,4)
    a=[2,4,8,12,16,24,32,48,80,120,160,161,191,221,241,260]
    q=['8·1·1','7·2·1','6·2·2','5·3·2','4·3·3','3·3·4','4·2·4','2·3·5']
    terms=['합계','데이터','패턴','분산']
    if f==0 or f==15:note=f'후보 중 {a[v]}번째에서 출발'
    elif f==1:note=q[v%8]+(' 순서 자유' if v<8 else ' 차례대로 순환')
    elif f==7:note=['상위 160개','중위 60개','하위 40개','260개 전체'][k]+f'에서 {4+2*s}회 출발해 B032와 비교'
    elif f==10:note=f'{s+1}번째 구간에서 시작, 간격 {[1,3,7,9][k]}칸'
    elif f==14:note='앞 '+str([0,3,5,7][k])+'장 고정, '+['겹침만','총점 약하게','총점 강하게','패턴 점수'][s]
    else:
        names={2:['사용 횟수','최대 중복','3개 중복','횟수와 최대 중복'],3:['전체','상위 160','하위 100','각 구간 40장'],
          4:['16회','52회','156회','312회'],5:['균등','후보 3개 변경','과거 번호 3개 변경','후보 내 빈도대로'],
          6:['번호 사용 분산','기존 점수','하위 선호','각 구간 순환'],8:terms,9:['4등 이상','본번호 5개 이상','2개 이상 중복','혼합'],
          11:['빈도 높음','빈도 낮음','평균 근접','범위 넓음'],12:terms,13:['최근 자주','최근 드물게','빈도 증가','미출현 기간']}
        note=names[f][k]+f', 강도 단계 {s+1}'
    return families[f],note
def get(name):
    return json.loads((HERE/name).read_text())
def formats(label):
    report=get(label+'-metrics.json')
    data=report['methods']
    result={}
    for key,t in data.items():
        k=int(key)
        extra=report['matches'].get(key,{})
        result[k]=[t['hits'],f"{t['pct']:.3f}%",t['hits']-data['0']['hits'],
                    '' if t['cond'] is None else f"{t['cond']:.3f}%",*t['grade5to1'],
                    f"{extra['fairPct']:.4f}%" if extra else '']
    for tag in ['hybrid','multi']:
        for name,entry in get(label+'-'+tag+'.json').items():
            result[name]=[entry['hits'],f"{entry['pct']:.3f}%",entry['hits']-data['0']['hits'],f"{entry['conditional']:.3f}%",
                         *entry['grade5to1'],f"{entry['exactPct']:.4f}%"]
    return result
def write_table():
    first,second,new=map(formats,['prior12','prior4','new16'])
    ranking=get('field.json')['ranking']
    hdr=['적중 묶음','적중률','B032 대비 묶음 차이','당첨 후보가 있을 때 적중률','5등','4등','3등','2등','1등','공정 추첨 시 적중 확률']
    more={'S1':('여러 장 교체','C260에서 1~3장씩 교체'), 'S2':('여러 장 교체','C259에서 앞 5장 유지'),**{f'H{i}':('밀집군과 희소군 혼합',f'두 군에서 각 {i}장으로 시작') for i in [1,2,3]}}
    with (HERE/'최종10게임_비교.csv').open('x',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['코드','기존 12시드 탐색 순위','유형','조건']+[s+' '+h for s in ['기존 12시드 3036묶음','추가 4시드 1012묶음','신규 16시드 4048묶음'] for h in hdr])
        for k in [0,262,263,261]+ranking+list(more):
            name=f'C{k:03}' if type(k)==int else k
            info=more[k] if k in more else describe(k)
            w.writerow([name,ranking.index(k)+1 if k in ranking else '',*info,*first[k],*second[k],*new[k]])
    print('saved candidate, diagnostic and reference rows',len(first))
def concise(tag):
    t=get(tag+'-metrics.json')
    out={}
    for i,d in t['methods'].items():
        id=int(i)
        out[id]=dict(hits=d['hits'],pct=d['pct'],grades=d['grade5to1'],fair=t['matches'].get(i,{}).get('fairPct'))
    for suffix in ['hybrid','multi']:
        for k,d in get(tag+'-'+suffix+'.json').items():
            out[k]=dict(hits=d['hits'],pct=d['pct'],grades=d['grade5to1'],fair=d['exactPct'])
    return out

def combine():
    panels=[f'p{i}' for i in range(2,31,4)]
    data=[np.load(HERE/f'{t}-all.npz') for t in panels]
    allg=np.concatenate([v['grades'] for v in data])
    for tag in ['multi','hybrid']:
        allg=np.concatenate([allg,np.concatenate([np.load(HERE/f'{t}-{tag}.npz')['grades'] for t in panels])],axis=1)
    assert allg.shape==(8096,269,10)
    d={'grades':allg}
    labels=list(range(264))+['S1','S2','H1','H2','H3']
    report=[concise(t) for t in ['prior12','prior4','new16']]
    bases=[3036,1012,4048]
    assert all(len(x)==len(labels) for x in report)
    g=(allg>0).any(axis=-1)
    h=g.sum(axis=0)
    grade=np.stack([(allg==k).sum(axis=(0,2)) for k in range(5,0,-1)],axis=1)
    summary={}
    qualify=np.concatenate([(r['poolGrade']>0).any(axis=1) for r in data])
    assert not g[~qualify,:262].any() and not g[~qualify,264:].any()
    leader=max(range(1,261),key=lambda j:(h[j],grade[j,1:].sum(),-j))
    for j,key in enumerate(labels):
        results=[r[key] for r in report]
        assert sum(x['hits'] for x in results)==h[j]
        assert np.array_equal(grade[j],np.sum([x['grades'] for x in results],axis=0))
        fair=np.average([x['fair'] for x in results],weights=bases) if results[0]['fair'] else None
        seps=g[:,j].reshape(32,253).sum(axis=1)
        item=dict(hits=int(h[j]),pct=100*h[j]/8096,grade5to1=grade[j].tolist(),fair=fair,
            byGroup=[x['hits'] for x in results],new8vs8=[int(seps[16:24].sum()),int(seps[24:].sum())],
            cond=100*h[j]/qualify.sum() if j not in (262,263) else None,
            windows=[int(g[:,j].reshape(32,253)[:,a:b].sum()) for a,b in [(0,100),(100,200),(200,253)]])
        summary[key]=item
    special={}
    for label,start,end in [('all',0,8096),('new',4048,8096),('last',6072,8096)]:
        segment=allg[start:end]
        chosen=[0,121,122,260,264,268,leader]
        eligible=int(qualify[start:end].sum())
        reportset={}
        for j in sorted(set(chosen)):
            reportset[labels[j]]=vs(dict(grades=segment),j)
        special[label]=dict(eligible=eligible,comp=reportset)
    ranking=get('field.json')['ranking']
    cnt=g[4048:].sum(axis=0)
    winners=[j for j in ranking if (h[j]>h[0] and cnt[j]>cnt[0])]
    both=[j for j in ranking if all(x[j]['hits']>x[0]['hits'] for x in report)]
    info=dict(retrospectiveBest=leader,eligible=int(qualify.sum()),summary=summary,comparison=special,allAhead=len(winners),
               aheadEveryGroup=both,top10Repeat=[j for j in ranking[:10] if cnt[j]>cnt[0]],
               selectedP=adjusted(dict(grades=allg[:,:264]),leader))
    writej('all32.json',info)
    print('32 seed retrospective',leader,summary[leader],info['aheadEveryGroup'],info['selectedP'],flush=True)
    print('new8 vs reserved8',[(j,summary[j]['new8vs8']) for j in [0,121,122,260,262,263,'S1','H3']])
if __name__=='__main__':
    write_table()
    combine()
