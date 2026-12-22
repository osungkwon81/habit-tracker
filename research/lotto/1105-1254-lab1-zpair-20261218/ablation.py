from zpick import *
from resume import changes
def test(i,p):
 n=len(groups[i]);pref=['','추가'][i];s,x=source(i);tr=old.truth()
 fixed=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3
 raw=np.stack([np.fromfile(f'runs/0/{k}.raw','i4').reshape(150,5).sum(1) for k in groups[i]])
 obs=waitfor(out/(pref+'요약.json'),35)
 wh=[('0',0),('Y',3.5),('V',7),('h',14)]
 rules=read('sel/등록.json')['rules']
 labs=list(dict.fromkeys([p['fixed'][k] for k in base[1:]+['main','maxgain']]))
 keys=[rules[c][0] for c in labs];values={};diag=[];result=[]
 for t,rate in wh:
    ix,meta=get(t,i);a=load(t,i)['options']
    choice=a[np.arange(n)[:,None,None],np.arange(150)[None,:,None],ix[:,:,labs]-7]
    v=choice['v'];g=np.sort(choice['g'],axis=-1)
    if t=='0':g0=g
    d=grade(g,tr);hit=d.sum(-1)>0
    solo=hit&~fixed[:,:,None];joint=hit|fixed[:,:,None]
    used=np.fromfile(f'sel/{t}{i}.reach','u1').reshape(n,150,96)
    use=np.take_along_axis(used,ix[:,:,labs]-7,2)
    if t=='0':sd=raw.std();m=raw.mean()
    else:sd=obs['raw'][t]['sd'];m=obs['raw'][t]['mean']
    values[t]=[]
    for j,k in enumerate(keys):
        prob=v[:,:,j].mean((0,1))*100/N
        a0=dict(rate=rate,label=k,raw=m,sd=sd,prob=prob,changed=np.any(g[:,:,j]!=g0[:,:,j],axis=-1).sum(),forced=use[:,:,j].sum(),hits=hit[:,:,j].mean()*100,sole=solo[:,:,j].sum()/n,joint=joint[:,:,j].mean()*100)
        values[t].append(a0)
        result.append([k,t,rate,m,sd,*prob,a0['changed'],a0['forced'],a0['hits'],a0['sole'],a0['joint']])
 table(pref+'보완대조',['고정규칙 원본 집중률 평균 표준편차 자체확률 합산확률 변경묶음 집중출신 최종당첨률 단독회차 합산당첨률'.split()]+result)
 save(out/(pref+'보완대조.json'),dict(when=time.time(),rules=keys,main=keys[labs.index(p['fixed']['main'])],results=values))
 print(i,keys,int(time.time()),flush=True)
if __name__=='__main__':
 p=plan()
 waitfor('대조완료.json',35)
 for i in range(2):test(i,p)
