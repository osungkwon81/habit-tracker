from baseutil import *
codes=getcodes('train')
z=np.stack([np.fromfile(out/f'train/{i}.scores','u1').reshape(150,len(codes),10) for i in train])
rank,chunks,mean,worst,upper=evaluate_design(codes,z)
selected=codes[:8]
for fam in range(2,20):
    selected.append(next(codes[i] for i in rank if codes[i]//100==fam))
assert len(set(selected))==26
names={i:code_name(i) for i in codes}
write_design('첫탐색.csv',codes,z,names,selected)
for i in selected:
    j=codes.index(i)
    print(i,names[i],np.round(chunks[:,j]*100,2),round(100*mean[j],2),round(100*worst[j],2))
writecodes('main',selected);writecodes('reserve',selected)
save(out/'첫선정.json',dict(created=now(),n=len(codes)-2,selected=selected,policy='3구간 중 가장 낮은 대조 차이 우선, 전체 적중률, 4등 이상 회차, 번호 순',inputs={str(p):digest(p) for p in [Path('pick.py'),Path('baseutil.py'),Path('train.sha256'),out/'첫탐색.csv',out/'main.codes',out/'reserve.codes',*sorted((out/'train').glob('*.scores'))]},names={i:names[i] for i in selected}))
