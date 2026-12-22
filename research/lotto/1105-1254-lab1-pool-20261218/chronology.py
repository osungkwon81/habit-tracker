from output_pool import *
rows=['구분 방식 기간 고정20확률% 자체확률% 합산확률% 단독확률% 공통적중확률% 고정미적중시실험실1조건부확률% 고정20적중률% 자체적중률% 합산적중률% 단독평균'.split()]
for part,lab in zip(['main','extra'],['기본','추가']):
    d=summary(part)['details']
    s=original(part)
    assert (s['fixed']>0).all() and (s['fixed']<s['refs']['v'][:,:,:,1].min(2)).all()
    for name in reportkeys(frozen()):
        for term,lo,hi in bands:
            b=d[name]['bins'][term]
            f=s['fixed'][:,lo:hi].mean()*100/N
            a,j=b['prob'];x=j-f
            obs=(b['j']-b['b'])*100.0/(len(s)*(hi-lo))
            rows.append([lab,name,term,f,a,j,x,a-x,100*x/(100-f),obs,b['p'],b['jp'],b['solo']])
            if name=='X-SN10' and lab=='기본':print(rows[-1])
write('합산구성',rows)
q=summary()
print(q.keys(),frozen()['counts'])
print(q['details']['X-SN10']['ci'])
print(q['details']['X-SN01']['ci'])
print(read(result/'전체검산.json').keys())
