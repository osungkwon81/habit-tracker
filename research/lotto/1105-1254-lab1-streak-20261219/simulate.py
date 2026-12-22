from observed import *
trials=16384
def one_trial():
 state=0xD18A27610346DE91^0x168de22ca451e7bd
 mask=2**64-1
 def roll():
    nonlocal state
    while True:
        state=(state+0x9E3779B97F4A7C15)&mask
        q=state
        q=(q^(q>>30))*0xBF58476D1CE4E5B9&mask
        q=(q^(q>>27))*0x94D049BB133111EB&mask
        q^=q>>31
        if q>=2**64%45:return 1<<(q%45)
 for j in range(150):
    x=0
    while x.bit_count()<6:x|=roll()
    b=roll()
    while x&b:b=roll()
    yield x,b
def confirm(s,m,mg):
 t=np.array(list(one_trial()),'u8')
 n=len(mg);fake=grade(m['g'].reshape(1,150,-1,10),t).reshape(150,n,2,5)
 h=((fake>0)*np.arange(1,6)).max(-1)
 fixed=(np.bitwise_count(s['anchor']&t[:,0,None])>=3).any(-1)
 control=gates(s['seed'])
 ref=np.zeros((n,9),'i4')
 for i,g in enumerate(mg):
    prev=run=dry=0
    for j in range(150):
        v=[False,prev>0,prev==1,prev>=2,run>=2,dry>=2,j>0 and not fixed[j-1],prev>0 and not fixed[j-1],control[j]]
        level=h[j,i,int(v[g])];win=level>0
        ref[i,0]+=int(prev>0 and win);ref[i,1]+=int(run>=2 and win)
        ref[i,2]+=int(level>=2);ref[i,3]+=int(level>prev>0)
        run=(run+1)*int(win);dry=(dry+1)*int(not win);prev=level
        ref[i,4]=max(run,ref[i,4])
        ref[i,5:]+=np.asarray([win,win and not fixed[j],win or fixed[j],level>=3],int)
 return ref
def main():
 save('모의검산정정.json',dict(when=time.time(),salt='0xD18A27610346DE91 ^ ((i+1)*0x168de22ca451e7bd)',trials=trials,scope='동일 추첨 경로를 모든 방식과 시드에 적용. 미리 생성된 회차 메뉴 고정, 전략 전환만 모의 당첨으로 갱신.',proof={k:sha(k) for k in ['sim.cpp','sim','simulate.py','evaluate.cpp']}))
 meta,m,ix=loadmenu();s,_=allrefs()
 keys=meta['keys'];k=len(keys);g=meta['gates']
 a=np.empty((ns,150,21),'u8');a[:,:,0]=s['seed'];a[:,:,1:]=s['anchor']
 def task(j):
    data=np.array(g,'i4').tobytes()+a[j].tobytes()+np.ascontiguousarray(m['g'][j]).tobytes()
    before=time.time()
    result=subprocess.check_output(['./sim',str(k),str(trials)],input=data)
    x=np.frombuffer(result,'u1').reshape(trials,k,9)
    assert np.array_equal(x[0],confirm(s[j],m[j],g))
    if j%5==0:print(seeds[j],round(time.time()-before,2),int(time.time()),flush=True)
    return x
 with ThreadPoolExecutor(max_workers=3) as pool:data=np.stack(list(pool.map(task,range(ns))))
 stats=read(out/'실측.json')['details'];q=data[:71].mean(0);z=keys.index(zkey)
 fields=['연속쌍','3연속','4등이상','등수상승','최장','자체','단독','합산','3등이상']
 lines=[];ret={}
 for j,key in enumerate(keys):
    value=stats[key]['최근150'];raw=np.array([value['pairs'],value['triple'],value['high'],value['better'],value['streak'],value['own']*1.5,value['solo'],value['joint']*1.5])
    ret[key]={'mean':q[:,j].mean(0),'obs':raw,'range':np.quantile(q[:,j],[.025,.975],axis=0),'comparison':np.quantile(q[:,j]-q[:,z],[.025,.975],axis=0)}
    for h,field in enumerate(fields):
        lo,hi=ret[key]['range'][:,h];u,v=ret[key]['comparison'][:,h]
        lines.append([key,field,raw[h] if h<len(raw) else '',ret[key]['mean'][h],lo,hi,u,v])
 table('균등모의비교','설정 항목 과거 모의평균 하한 상한 Z대비하한 Z대비상한',lines)
 save(out/'모의요약.json',dict(when=time.time(),trials=trials,report=ret,hash=hashlib.sha256(data.tobytes()).hexdigest(),extra=data[71:].mean((0,1))))
 print('complete',time.time(),flush=True)
if __name__=='__main__':
 zkey=z;main()
