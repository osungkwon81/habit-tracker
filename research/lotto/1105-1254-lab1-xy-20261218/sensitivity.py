from extra_score import *
p=waitExt();goals=p['goals']
keys=list(dict.fromkeys(base+['N-S910','N-T010']+[goals[k] for k in ('main','nGuard','protected','sameRule')]))
s,z=getnew(finalists(p),0)
data=np.concatenate([s['anchor'],z['g'][:,:,[finalists(p).index(k) for k in keys]].reshape(71,150,-1)],axis=-1).transpose(1,0,2).copy()
reps=40000;batch=5000;src=data.tobytes()
save(ext/'가상추첨계획.json',dict(keys=keys,reps=reps,when=time.time(),input=hashlib.sha256(src).hexdigest(),program=sha('sensitivity'),source=sha('sensitivity.cpp'),starts=list(range(0,reps,batch)),step=batch,rule='모든 비교군과 같은 회차의 시드에 같은 가상 본번호. 이미 고정된 게임으로만 비교. 후보 재선발 금지'))
def task(i):
    t=time.time()
    v=subprocess.check_output(['./sensitivity',str(len(keys)),str(i),str(batch)],input=src)
    a=np.frombuffer(v,'i4').reshape(3,batch,len(keys),2)
    assert (a[:,:,:,1]>=a[:,:,:,0]).all() and (a>=0).all() and (a<=3550).all()
    print('trials',i,round(time.time()-t,2),int(time.time()),flush=True)
    return a
with ThreadPoolExecutor(max_workers=2) as w:u=np.concatenate(list(w.map(task,range(0,reps,batch))),axis=1)
with (ext/'가상추첨.bin').open('xb') as f:u.tofile(f)
d=info()['details'];rows=[];maxz=0
for stage in [1,2,3]:
    count=stage*50;v=u[-stage:].sum(0)*100/(count*71)
    for m,tag in enumerate(keys):
        label='최근'+str(count)
        for k,obs in enumerate(['own','joint']):
            item=d[tag]['bins'][label]
            e=item['prob'][k]
            a=v[:,m,k]
            z=abs(e-a.mean())/a.std()*np.sqrt(reps)
            maxz=max(z,maxz)
            for j in [3,4]:
                if j==m:continue
                base0=d[keys[j]]['bins'][label]
                y=a-v[:,j,k];real=item[obs]-base0[obs]
                rows.append([tag,keys[j],count,['자체','합산'][k],e-base0['prob'][k],real,y.mean(),y.std(),*np.quantile(y,[.025,.5,.975]),(y<=real).mean()*100,(y>0).mean()*100])
extended('가상추첨비교',['방식 기준 회차수 지표 계산차%p 과거차%p 가상평균차%p 가상표준편차 하위2.5% 중앙값 상위2.5% 과거차이하비율% 가상우위비율%'.split()]+rows)
save(ext/'가상추첨기록.json',dict(time=time.time(),reps=reps,source=sha('sensitivity.py'),plan=sha(ext/'가상추첨계획.json'),digest=sha(ext/'가상추첨.bin'),maxZ=maxz))
print('done',reps,maxz,time.time(),flush=True)
