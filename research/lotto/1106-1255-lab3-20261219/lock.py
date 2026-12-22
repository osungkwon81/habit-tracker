from grade import *
import signals
a,b=read(out/'첫선정.json'),read(out/'학습선정.json')
primary=a['selected']+b['selected']
assert primary==getcodes('main')+getcodes('prediction')
for k in (a,b):
    for p,sha in k['inputs'].items():assert digest(p)==sha
names={i:code_name(i) for i in getcodes('train')}|{i:signals.desc(i) for i in getcodes('fit')}
assert len(names)==728 and len(primary)==38
for main,aux,keys in [('main','secondary','train'),('prediction','remaining','fit')]:
    writecodes(aux,[i for i in getcodes(keys) if i not in primary])
    (out/aux).mkdir()
save('comparison-plan.json',dict(fixed=now(),final=primary,other=getcodes('secondary')+getcodes('remaining'),names=names,
    purpose='36개 후보와 두 기준의 비교를 주 분석으로 유지한다. 탈락한 690개도 최근 구간 성적을 별도 공개하되 다시 선정하지 않는다.',
    family_size=36*2*3,metric='같은 회차에서 100시드 평균을 구해 150회, 100회, 50회로 각각 동일 가중',interval='짝지은 회차별 차이. 기본 95% 및 216개 비교 동시 보정. 5회 이동 블록 재추출을 별도로 제공.',
    exact='공정한 추첨의 당첨 범위 우선. 같으면 과거 데이터 의존도가 낮은 것을 우선한다. 구조 탐색에서 엄격히 더 넓은 구조가 발견되면 확률과 구조를 따로 보고한다.',
    sources={str(p):digest(p) for p in [Path('설계.md'),Path('보조점검.md'),Path('count.cpp'),Path('runner.cpp'),Path('learn.cpp'),Path('geometry.cpp'),out/'첫선정.json',out/'학습선정.json']}))
print('locked',now(),len(primary),len(names))
