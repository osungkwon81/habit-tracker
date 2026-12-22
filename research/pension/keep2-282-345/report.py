from train import *
def explain(m):
    _,family,layout,kind,*rules=m['rule']
    if not family:return '일의 자리와 십의 자리를 고정한 뒤 0000~9999 중 앞 네 자리를 균등하게 뽑았습니다.'
    part=['백·천·만·십만 자리를 각각 고릅니다.','백·천 자리를 한 쌍으로 먼저 고르고 만·십만은 개별 선택합니다.',
          '백·천 자리를 개별 선택하고 만·십만은 한 쌍으로 고릅니다.','백·천 자리와 만·십만 자리를 두 자리씩 고릅니다.']
    scope=['네 세트에 공통 규칙을 사용합니다.','앞 2세트와 뒤 2세트를 구분합니다.','네 세트에 서로 다른 규칙을 적용합니다.',
           '십의 자리 홀짝으로 나눕니다.','일의 자리 홀짝으로 나눕니다.','십의 자리가 0~4인지 5~9인지로 나눕니다.',
           '끝 두 숫자를 더해 4로 나눈 나머지로 구분합니다.','21회씩 구간을 나눴습니다.','끝 두 자리의 원형 거리가 2 이내인지로 나눕니다.',
           '앞뒤 두 세트와 끝 두 숫자의 반복을 함께 봅니다.']
    if kind<4:return part[kind]+' '+scope[layout]
    return '최근 '+str([8,16,32,63,126,282][rules[0]])+'회 범위에서 '+['과거의 네 자리 차이와 끝 두 자리를 이용해 계산합니다.',
        '오른쪽 인접 숫자에 따른 출현 비중으로 백의 자리부터 차례로 뽑습니다.',
        '끝 두 자리가 가까운 이력을 중심으로 과거 번호의 변화를 적용합니다.',
        '이웃한 두 숫자의 차이로 새 자리 값을 결정합니다.'][family-17]
def report():
    d=json.loads(Path('results.json').read_text())
    roles=d['roles'];table=d['items'];st=d['stats']['test']
    labels=[('winner','사전 대표'),('control','무작위 사전 대표'),('test_five','5등 이상 최다'),('test_first','1등 최다 중 상위'),
            ('test_best','개선 항목 우선'),('test_pair','첫 2세트 우선'),('fixed','고정 규칙 대표'),('adaptive','훈련 규칙 대표')]
    show={0:'기준 A'}
    for key,title in labels:show.setdefault(roles[key],title)
    d['featured']=[[i,t] for i,t in show.items()]
    filenames=['comparison.csv','all-methods.csv']
    with open('comparison.csv','x',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['후보','역할','방식','범위','집계','7등','6등','5등','4등','3등','1등','상승','하락','기존 1등 유지'])
        for i in [0]+d['order']:
            x=table[str(i)];s=x['score'];name=d['labels'][s['family']] if i else '기준 A'
            x['label']=show.get(i,name);x['name']=name;x['how']=explain(x) if i else ''
            for key,n in [('f',4),('p',2)]:
                a=values(s,key);b=values(table['0']['score'],key)
                pairs=[(u[5 if n==4 else 4],v[5 if n==4 else 4]) for u,v in zip(x['trace'],table['0']['trace'])]
                for scope,vals in [('누적 이상',a),('최고 등수만',exact(a))]:
                    w.writerow([i or 'A',show.get(i,'부문별 사전 대표'),name,str(n)+'세트',scope,*vals,sum(l>r for l,r in pairs),sum(l<r for l,r in pairs),sum(l==r==6 for l,r in pairs)])
    with open('all-methods.csv','x',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['후보','방식','4세트 7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등','2세트 7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등','4세트 상승','4세트 하락','기존 1등 유지'])
        for row in read('scores.csv.gz'):
            w.writerow([row['id'],d['labels'][row['family']],*values(row),*values(row,'p'),row['up'],row['down'],row['kept']])
    a=table['0']['score'];b=table[str(roles['winner'])]['score']
    headline='상위 네 지표를 모두 높인 방식은 없었습니다.' if not st['passed'] else f'상위 네 지표가 모두 늘어난 방식은 {st["passed"]:,}개입니다.'
    desc={k:str(v) for k,v in dict(HEAD=headline,ID=roles['winner'],A5=a['f5'],N5=b['f5'],A1=a['f1'],N1=b['f1'],A7=a['f7'],A6=a['f6'],
        COUNT=f'{st["count"]:,}',RANDOM=f'{d["stats"]["random"]["count"]:,}',DATA=json.dumps(d,separators=(',',':'),ensure_ascii=False),JS=Path('view.js').read_text()).items()}
    html=Path('template.html.in').read_text()
    for k,v in desc.items():
        t='@@'+k+'@@';assert t in html,t
        html=html.replace(t,v)
    assert '@@' not in html
    with open('report.html','x') as f:f.write(html)
    with open('manifest.sha256','x') as out:
        for file in sorted(Path('.').iterdir()):
            if file.is_file() and not file.name.startswith('.') and file.name!='manifest.sha256':print(digest(file),file.name,sep='  ',file=out)
    print('Saved',len(html),'characters at',now())
if __name__=='__main__':report()
