from pool import *
import html
def describe(d):
    r=d['test']
    f=r['family']
    if f==-1:return '기존 A의 회차별 발급 기록입니다.'
    a=d['formula'][4:]
    win=[8,16,32,63,126,282]
    group=['모든 세트 공통','첫 두 세트와 뒤 두 세트','세트별','끝자리 홀짝','끝자리 0~4와 5~9','각 구간의 초·중·후반 21회씩','끝자리 홀짝과 세트 앞뒤','끝자리를 4로 나눈 나머지']
    if f==0:return '기준 A의 일의 자리와 발급 순서를 고정하고 위의 다섯 자리를 균등하게 추출했습니다.'
    if f==33:return '여섯 자리를 균등하게 추출했습니다. 네 세트의 일의 자리는 서로 다릅니다.'
    if f==19:return '직전 '+str(win[a[0]])+'회 이내에서 두 수의 차이를 구해 앞 다섯 자리를 한꺼번에 계산했습니다.'
    if f==20:return '직전 '+str(win[a[0]])+'회 이내에서 끝자리와 시점을 기준으로 과거 번호에 가중치를 두고 앞 다섯 자리를 추출했습니다.'
    if f in (21,22):
        return '직전 '+str(win[a[0]])+'회 이내의 번호에서 '+('끝자리별 00~99의 출현 분포로 두 자리를 같이 골랐습니다.' if f==21 else '이웃한 숫자 사이의 관계를 구해 오른쪽부터 순서대로 뽑았습니다.')
    if f>=29:
        return '직전 '+str(win[a[0]])+'회 이내의 당첨 이력만 썼습니다. '+{29:'일의 자리 후보를 먼저 뽑고 나머지 숫자를 조건부로 골랐습니다.',30:'끝 세 자리의 과거 출현 빈도로 후보의 순위를 정했습니다.',31:'끝 세 자리의 출현 간격과 빈도로 후보의 순위를 정했습니다.',32:'과거 끝 세 자리 차이를 사용해 새로운 끝 세 자리를 계산했습니다.'}[f]
    kind='십·백의 자리를 00~99 중 한 쌍으로 고른 뒤' if r['kind']==0 else '십·백의 자리를 따로 고른 뒤'
    return kind+' 천·만·십만의 자리를 채웠습니다. 규칙을 나눈 기준은 '+group[d['formula'][2]]+'입니다.'
def make():
    res=json.loads(Path('results.json').read_text())
    roles=res['roles'];record=res['detail'];names=res['names'];counts=res['totals']
    highlights=[]
    for role,title in [('same','A 끝자리 유지'),('independent','여섯 자리 독립'),('control','끝자리 유지 무작위'),('random','전체 무작위'),
        ('same_best','끝자리 유지 · 사후'),('same_first','끝자리 유지 · 1등 최다'),('same_six','끝자리 유지 · 6등 이상 최다'),
        ('independent_best','독립 · 7등 이상 충족 후 사후'),('independent_coverage','독립 · 7등 이상 최다'),('independent_first','독립 · 1등 최다')]:
        if role not in roles:continue
        idx=roles[role]
        if idx not in [v[0] for v in highlights]:highlights.append([idx,title])
    res['highlights']=highlights
    front={idx:title for idx,title in highlights}
    for idx in res['order']:
        v=record[str(idx)];test=v['test']
        v['name']='기준 A' if idx==0 else names[test['family']]
        v['label']=front.get(idx,v['name'])
        v['description']=describe(v)
    for file in ('comparison.csv','families.csv'):
        with open(file,'x',encoding='utf-8-sig',newline='') as out:
            w=csv.writer(out)
            if file=='comparison.csv':
                w.writerow(['방법','역할','산출 방식','범위','집계','7등','6등','5등','4등','3등','1등','상승','하락','기존 1등 유지','새로운 1등','1등 이탈','A와 같은 당첨 회차'])
                for idx in res['order']:
                    r=record[str(idx)];v=r['test']
                    for p,n in [('f',4),('p',2)]:
                        m=values(v,p)
                        for kind,data in [('누적 이상',m),('개별 최고 등수',exact(m))]:
                            w.writerow([idx or 'A',front.get(idx,'기준' if idx==0 else '부문 대표'),r['name'],str(n)+'세트',kind,*data,*[v[q+str(n)] for q in ['up','down','kept','new','lost','shared']]])
            else:
                w.writerow(['방식','서로 다른 발급','7등 이상 유지','목표 달성','사전 선정 번호','첫 4세트 7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등','첫 2세트 7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등'])
                for i,name in enumerate(names):
                    group=res['byFamily'][str(i)];id=roles['group'+str(i)];test=record[str(id)]['test']
                    w.writerow([name,group['unique'],group['eligible'],group['passed'],id,*values(test),*values(test,'p')])
    a=record['0']['test'];b=record[str(roles['same'])]['test'];c=record[str(roles['independent'])]['test']
    n=counts['same']['passed']+counts['independent']['passed']
    headline='모든 상위 등수 기준을 넘긴 방식은 없었습니다.' if not n else f'다섯 기준을 모두 넘긴 방식은 {n:,}개입니다.'
    stat=[]
    for member,label in [(0,'기준 A'),(roles['same'],'일의 자리 고정'),(roles['independent'],'여섯 자리 독립')]:
        r=record[str(member)]['test']
        stat.append('<tr><th>'+label+'</th>'+''.join('<td>'+str(v)+'</td>' for v in values(r))+'</tr>')
    repl=dict(DATA=json.dumps(res,ensure_ascii=False,separators=(',',':')),JS=Path('view.js').read_text(),
        HEAD=headline,STATIC=''.join(stat),TOTAL=f"{counts['same']['unique']+counts['independent']['unique']:,}",
        A1=a['f1'],B1=b['f1'],C1=c['f1'],A7=a['f7'],B7=b['f7'],C7=c['f7'])
    src=Path('template.html.in').read_text()
    for k,v in repl.items():
        place='@@'+k+'@@';assert place in src
        src=src.replace(place,str(v))
    assert '@@' not in src
    with open('report.html','x') as f:f.write(src)
    with open('manifest.sha256','x') as f:
        for p in sorted(Path('.').iterdir()):
            if p.is_file() and p.name!='manifest.sha256' and not p.name.startswith('.'):
                print(hashfile(p),p,sep='  ',file=f)
    print('Report',len(src),'characters. Completed',now())
if __name__=='__main__':make()
