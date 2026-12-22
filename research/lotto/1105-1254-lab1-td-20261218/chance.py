from finalists import *
p=freezeplan()
tags=baseline+list(dict.fromkeys([p['goals'][k] for k in ['main','trend','both']]))
s,x=games(0,tags);n=len(tags)
buf=np.concatenate([s['anchor'],x['g'].reshape(71,150,-1)],axis=-1).transpose(1,0,2).copy().tobytes()
runs=100000;block=5000
ex=prev/'sensitivity'
save(out/'가상계획.json',dict(time=time.time(),repetitions=runs,start=40000,block=block,tags=tags,draws=[1105,1254],seeds=groups[0],data=hashlib.sha256(buf).hexdigest(),source=sha(str(ex)+'.cpp'),exe=sha(ex),program=sha('chance.py'),selection=sha(out/'후보확정.json'),purpose='확정된 조합에 같은 가상 추첨 결과를 적용해 적중률 차이의 변동 폭을 본다. 후보 선택이나 운영 변경에 사용하지 않는다.'))
def compute(offset):
    t=time.time()
    v=subprocess.check_output([str(ex),str(n),str(offset),str(block)],input=buf)
    z=np.frombuffer(v,'<i4').reshape(3,block,n,2)
    assert 0<=z.min() and z.max()<=71*50 and (z[:,:,:,1]>=z[:,:,:,0]).all()
    print(offset,round(time.time()-t,2),int(time.time()),flush=True)
    return z
with ThreadPoolExecutor(max_workers=2) as w:allv=np.concatenate(list(w.map(compute,range(40000,40000+runs,block))),axis=1)
with (out/'가상추첨.bin').open('xb') as fp:allv.tofile(fp)
q=read(out/'요약.json')['details'];rows=[];check=[]
for count in (50,100,150):
    y=allv[-(count//50):].sum(0)*100./(71*count)
    k='최근'+str(count)
    for j,tag in enumerate(tags):
        for h,metric in enumerate(('own','joint')):
            now=q[tag]['bins'][k]
            v=y[:,j,h]
            expected=now['prob'][h]
            check.append(abs(v.mean()-expected)*math.sqrt(runs)/v.std())
            for i,label in enumerate(baseline):
                if j==i:continue
                ref=q[label]['bins'][k]
                u=v-y[:,i,h]
                e=expected-ref['prob'][h];real=now[metric]-ref[metric]
                rows.append([tag,label,count,['자체','합산'][h],e,real,u.mean(),u.std(),*np.quantile(u,[.025,.5,.975]),(u>0).mean()*100,(u==0).mean()*100])
table('가상추첨',['후보 기준 기간 항목 확률차%p 실적차%p 가상평균%p 표준편차 하위2.5% 중앙값 상위2.5% 후보우위% 동률%'.split()]+rows)
save(out/'가상검산.json',dict(time=time.time(),repetitions=runs,combos=sha(out/'가상계획.json'),data=sha(out/'가상추첨.bin'),source=sha('chance.py'),maxZ=float(max(check))))
