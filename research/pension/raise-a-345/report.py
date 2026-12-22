from datetime import datetime,timezone
from pathlib import Path
from html import escape
import hashlib,json,math
from selection import read,metrics,rows,ranked,FIELDS
from supplement import extra,write_csv

def table(head,rows):
    return ('<div class="wrap" tabindex="0"><table><thead><tr>'+
            ''.join('<th scope="col">'+escape(str(x))+'</th>' for x in head)+'</tr></thead><tbody>'+
            ''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>')

def basic(d):
    old=d['base']
    new=d['items']['660002719']['345']
    entries=[]
    for i,grade in enumerate(['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등']):
        entries.append([grade,*[sum(v[k]>i for v in series) for k in [4,5] for series in [old,new]]])
    return ('<h2>첫 2세트와 첫 4세트 · 660002719번</h2>'+
            table(['구분','A 2세트','후보 2세트','A 4세트','후보 4세트'],entries)+
            '<p>브라우저에서 열면 다른 후보와 회차별 번호, 등수 변화를 볼 수 있습니다.</p>')
def assessment(d,st,online):
    base=next(r for r in read('scores.csv') if r['id']=='0' and r['from']=='283')
    frozen=[r for (fit,i,b),r in st.items() if fit==282 and b==283]
    sequential=[r for r in online if r['from']=='283']
    assert len(frozen)==7320 and len(sequential)==4800
    assert all(int(r['f1'])<=int(base['f1']) for r in frozen+sequential)
    cols=['첫 4세트','7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등']
    test=[['기존 A',*metrics(base)[6:]]]
    for key,caption in [(660002719,'개별 등수별 증가'),(650000103,'과거 30회 상승'),(650000063,'사후 1등 최다 방식'),(650000100,'구간별 증가 방식')]:
        test.append([str(key)+' · '+caption,*metrics(st[282,key,283])[6:]])
    leader=ranked(st,282)[0]
    test.append([str(leader)+' · 282회 기준 1위',*metrics(st[282,leader,283])[6:]])
    print('Time-split 4',test)
    both=[['기존 A',*metrics(base)[:6]]]+[[k,*metrics(st[282,k,283])[:6]] for k in [660002719,650000103,650000063,650000100,leader]]
    h=[]
    for band,label in [(62,"단일 설정"),(63,"다섯 점수군 투표"),(65,"세트별 설정"),(66,"기간별 합의")]:
        key=ranked(st,282,band)[0];r=st[282,key,283]
        h.append([label,key,*metrics(r)[7:]])
    safe=[r for r in frozen+sequential if all(a>=b for a,b in zip(metrics(r)[7:],metrics(base)[7:]))]
    improved=[r for r in safe if metrics(r)[7:]!=metrics(base)[7:]]
    assert len(improved)==102
    return (f'<p>후반 283~345회 63번을 비교했습니다. 282회까지만 보고 규칙을 정한 7,320개 설정과 매회 갱신한 4,800개 설정 중 <b>A의 1등 5회를 넘긴 경우는 0개</b>였습니다. 상위 등수의 횟수를 하나도 줄이지 않고 한 항목 이상 높인 설정은 {len(improved)}개였습니다. 이 숫자에는 중복 설정이 포함됩니다.</p>'+
            table(cols,test)+
            '<p class="note">같은 실험 번호라도 앞 구간으로 돌아가 세부 설정을 다시 정했습니다. 345회까지 고른 번호를 283회부터 알고 있었다고 가정하지 않았습니다. 282회 기준 1위는 이후 성적과 무관하게 선정했습니다.</p>'
            '<details><summary>첫 2세트와 방법별 대표의 후반 성적</summary>'+
            table(['첫 2세트',*cols[1:]],both)+table(['방식','282회 대표',*cols[2:]],h)+'</details>'
            '<p>기준 A 자체도 345회까지의 결과를 보고 골랐습니다. 이 비교는 추가 규칙의 선정에만 시간 순서를 적용한 진단입니다. A가 앞으로 더 잘 맞는다고 입증된 것도 아닙니다.</p>')
def confidence(n,k):
    z=1.95996398454
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/(1+z*z/n)
    return f'{100*max(0,center-half):.1f}~{100*min(1,center+half):.1f}%'
def control():
    orig=list(read('null.csv'))
    assert all(int(v['trial'])==i for i,v in enumerate(orig))
    merged=[v for v in read("portfolio-null.csv") if v['id']=='650000063']
    assert len(merged)==512 and all(int(v['trial'])==i for i,v in enumerate(merged))
    data=[]
    def count(label,items,predicate):
        n=len(items);k=sum(predicate(v) for v in items)
        data.append([label,f'{k:,} / {n:,}',f'{100*k/n:.2f}%',confidence(n,k)])
    count('기본 방식 중 4세트 상위 등수 모두 증가',orig,lambda r:int(r['strict4'])>0)
    count('기본 방식 중 2세트까지 모두 증가',orig,lambda r:int(r['strictBoth'])>0)
    count('650000063번 절차로 1등 18회 이상',merged,lambda r:int(r['f1'])>=18)
    count('같은 절차로 5개 기록이 모두 관찰값 이상',merged,lambda r:all(int(r[k])>=v for k,v in zip(FIELDS[7:],[56,29,21,19,18])))
    exact=[v for v in read('exact-null.csv') if int(v['trial'])>=0]
    assert len(exact)>0 and all(int(v['trial'])==i for i,v in enumerate(exact))
    count('660002719번 절차로 1등 16회 이상',exact,lambda r:int(r['f1'])>=16)
    count('660002719번 절차로 개별 등수 증가 및 1등 16회 이상',exact,lambda r:r['fixedExact']=='1' and int(r['f1'])>=16)
    count('기간 합의 3,600개 중 개별 등수 증가 및 1등 16회 이상',exact,lambda r:int(r['atLeast16'])>0)
    print('Simulation counts',data)
    return ('<p>각 회차에서 A가 이미 맞힌 자릿수와 끝자리는 보존했습니다. 첫 불일치 자리에는 A와 다른 숫자를 무작위로 넣고 그 왼쪽은 균등하게 다시 뽑았습니다. 이 가상 이력에서 점수 계산과 규칙 선택을 다시 했습니다.</p>'+
            table(['가상 이력에서의 결과','해당 이력 / 전체','비율','95% 구간'],data)+
            '<p>660002719번 한 가지 절차로 개별 등수가 모두 늘고 1등이 16회 이상인 경우는 <strong>128개 중 8개</strong>였습니다. 같은 조건으로 3,600개 방식을 비교해 하나만 골라도 되는 경우에는 <strong>128개 중 76개</strong>였습니다. 많은 후보를 비교할수록 우연히 과거 성적이 좋은 방법을 찾기 쉽습니다.</p>'
            '<p class="note">네 번째 행은 6·5·4·3등 이상 및 1등을 각각 56·29·21·19·18회 이상 맞힌 경우입니다. 마지막 행은 두 평가 구간에서 첫 2세트와 4세트의 개별 등수가 모두 늘고 전체 첫 4세트의 1등이 16회 이상인 방식이 하나라도 있었던 경우입니다. 모든 행에서 가상 이력을 일부 공유하므로 합산하지 않습니다. 윌슨 95% 구간은 가상 이력에서의 비율에만 해당합니다. 실제 당첨 확률을 추정하거나 A를 고른 과정과 전체 탐색을 통계적으로 보정할 수는 없습니다.</p>')
def method_stats(st,online):
    selected=[r for (fit,i,b),r in st.items() if fit==345 and b==2]
    stream=[r for r in online if r['from']=='2']
    all_rows=selected+stream
    def unique(records):return len({v['sha256'] for v in records})
    def stats(name,records):
        return [name,f'{len(records):,}',f'{unique(records):,}',f'{unique(v for v in records if int(v["tier"])>=1):,}',f'{unique(v for v in records if int(v["tier"])==3):,}']
    figures=[stats(label,[v for v in selected if int(v['id'])//10000000==b]) for b,label in [(62,'단계별 숫자 교체'),(63,'규칙 투표'),(65,'세트별 구성'),(66,'여러 기간의 합의')]]
    figures.extend([stats('매회 갱신',stream),stats('전체 중복 제거',all_rows)])
    assert len(all_rows)==12120 and all(v['tier']=='0' for v in stream)
    info={int(r['id']):r for r in read('trends.csv') if int(r['id'])}
    assert set(info)=={int(r['id']) for r in selected if int(r['tier'])>0}
    strict=[v for v in selected if int(v['tier'])==3]
    rise1=unique(v for v in strict if info[int(v['id'])]['firstMask']=='7')
    riseall=unique(v for v in strict if info[int(v['id'])]['allMask']=='7')
    print('Settings and paths',figures,'trend',rise1,riseall)
    return (table(['방식','설정 수','발급 경로 수','4세트 모두 개선','2세트도 모두 개선'],figures)+
            f'<p>발급 경로는 2~345회에 걸친 여섯 자리 1,376개와 세트 순서를 비교해 중복을 제거했습니다. 345회 전체로 고른 설정과 시간순으로 갱신한 설정의 결과를 정리했습니다. 첫 2세트까지 모두 개선된 경로 중 1등 횟수가 세 가지 분할에서 모두 계속 늘어난 경우는 {rise1:,}개, 6등부터 1등까지 모두 연속 증가한 경우는 {riseall:,}개입니다.</p>')
def build():
    start,end=[datetime.fromisoformat(s.replace('Z','+00:00')) for s in Path('times.txt').read_text().splitlines()]
    assert (end-start).total_seconds()==1800 and datetime.now(timezone.utc)>=end
    st=rows(('audit.csv','portfolios.csv','agreement.csv'))
    online=list(read('online.csv'))
    d=json.loads(Path('selected.json').read_text())
    four,both,safe=extra(d,st,online)
    desc=f'2~345회와 18~345회 양쪽에서 개별 등수별로도 모두 증가한 서로 다른 결과는 첫 4세트에서 {four}개, 첫 2세트까지 함께 보면 {both}개였습니다. 그중 A보다 회차별 등수가 내려간 적이 없는 결과는 {safe}개였습니다.'
    raw=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    theme=Path('../78073164-tens-345/template.html.in').read_text().split('<style>')[1].split('</style>')[0]
    text=Path('template.html.in').read_text()
    for slot,v in dict(CSS=theme,VIEW=Path('view.js').read_text(),DATA=raw,BASIC=basic(d),VALIDATION=assessment(d,st,online),METHODS=method_stats(st,online),CONTROL=control(),COUNTS=desc).items():
        token='@@'+slot+'@@'
        assert text.count(token)==1
        text=text.replace(token,v)
    assert '@@' not in text
    write_csv(d)
    with open('results.html','x') as out:out.write(text)
    paths=sorted(p for p in Path().iterdir() if p.is_file() and not p.name.startswith('.'))
    paths.extend(Path('../first-digit-345')/n for n in ['manifest.sha256','rounds.csv','finalists.csv'])
    paths.extend([Path('../unified-500-345/history.txt'),Path('../78073164-tens-345/template.html.in')])
    with open('manifest.sha256','x') as out:
        for p in paths:print(hashlib.sha256(p.read_bytes()).hexdigest(),p,sep='  ',file=out)
    print('Saved',len(text),'characters and',len(paths),'hashes')
if __name__=='__main__':build()
