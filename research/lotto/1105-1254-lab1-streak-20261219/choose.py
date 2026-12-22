from catalog import *
from controls import allrefs
def gates(salts):
 x=salts^np.uint64(0x9DB44188B073CE05);x=x+np.uint64(0x9E3779B97F4A7C15)
 x=(x^(x>>30))*np.uint64(0xBF58476D1CE4E5B9)
 x=(x^(x>>27))*np.uint64(0x94D049BB133111EB)
 x=x^(x>>31);assert np.all(x>=616)
 return x%1000<225
def arrayrefs(take,upto):
 seq=[seeds[j] for j in take]
 s,x=allrefs();s=s[take,:upto]
 path=folder('united');m=len(atoms())
 ix=np.stack([np.fromfile(f'cases/{k}.ix','u1').reshape(150,m)[:upto] for k in seq])
 raw=np.stack([np.fromfile(path/f'{k}.bin',dataTypeFor(244))['options']['v'][:upto] for k in seq])
 v=raw[np.arange(len(seq))[:,None,None],np.arange(upto)[None,:,None],ix]
 return s,v
def expected(s,v,ps):
 # Trigger probabilities under an independent uniform draw with fixed menus.
 n,t=s.shape;k=len(ps)
 aa,bb,m=np.array([r[1:] for r in ps]).T
 A=v[:,:,:,0]/N;J=v[:,:,:,1]/N;C=s['fixed']/N;mask=gates(s['seed'])
 wh=[np.flatnonzero(m==h) for h in range(9)]
 prev=np.zeros((n,k));repeat=prev.copy();off=prev.copy();exposure=prev.copy()
 both=np.zeros((n,k));once=both.copy()
 tot=np.zeros((n,k,6))
 high=113500/N
 for j in range(t):
    run=np.zeros((n,k));win=run.copy()
    if j:
        for h,p in enumerate(wh):
            if not len(p) or h==0:continue
            if h==1:run[:,p]=win[:,p]=prev[:,p]
            if h==2:run[:,p]=win[:,p]=prev[:,p]-high
            if h==3:run[:,p]=win[:,p]=high
            if h==4:run[:,p]=win[:,p]=repeat[:,p]
            if h==5:run[:,p]=off[:,p]
            if h==6:
                run[:,p]=1-C[:,j-1,None]
                win[:,p]=exposure[:,p]-C[:,j-1,None]
            if h==7:run[:,p]=win[:,p]=exposure[:,p]-C[:,j-1,None]
    p=wh[8]
    run[:,p]=mask[:,j,None];win[:,p]=prev[:,p]*run[:,p]
    a=A[:,j,aa];d=A[:,j,bb]-a
    cur=a+d*run;exposure=J[:,j,aa]*(1-run)+J[:,j,bb]*run
    repeat=prev*a+win*d
    off=(1-prev)*(1-a)-(run-win)*d if j else np.zeros_like(prev)
    tot[:,:,0]+=cur;tot[:,:,1]+=exposure;tot[:,:,2]+=repeat
    if j:tot[:,:,3]+=prev
    tot[:,:,4]+=run;tot[:,:,5]+=win
    prev=cur
 out=tot.mean(0)
 out[:,0:2]*=100./t
 return out
def metrics(g):
 win=g>0
 return np.stack([(win[:,1:]&win[:,:-1]).sum((0,1)),(g>=2).sum((0,1)),(win[:,:-1]&(g[:,1:]>g[:,:-1])).sum((0,1))],-1)/len(g)
def expectedcounts(t):
 a=.2255;b=113500/N;c=2350/N;d=70/N;f=10/N
 return np.asarray([(t-1)*a*a,t*b,(t-1)*((a-b)*b+(b-c)*c+(c-d)*d+(d-f)*f)])
def run():
 p=read('선발등록.json')
 for f,d in p['inputs'].items():assert sha(f)==d
 for f,d in read('선발완료.json')['files'].items():assert sha(f)==d
 rules=p['policies'];k=len(rules);assert rules[0][0]=='S_Z'
 subprocess.run(['./evaluate',str(len(p['atoms'])),str(k)],check=True)
 def load(name):return np.fromfile('rounds/'+name,'u1').reshape(71,100,k)
 g=load('grades');q=load('signatures')
 rates=np.fromfile('rounds/rates','i8').reshape(71,k,2).mean(0)/N
 full=metrics(g);half=np.stack([metrics(g[:,:50]),metrics(g[:,50:])])
 diff=(full-full[0])/np.sqrt(expectedcounts(100))
 worst=((half-half[:,0:1])/np.sqrt(expectedcounts(50))).min((0,2))
 marks=diff.min(1);mean=diff.mean(1)
 gaps=rates-rates[0];both=gaps.min(-1)>=0
 state,menu=arrayrefs(np.arange(71),100)
 forecast=np.concatenate([expected(state,menu,rules[j:j+512]) for j in range(0,k,512)])
 assert np.allclose(forecast[:len(p['atoms']),:2],rates[:len(p['atoms'])],atol=1e-10,rtol=0)
 def score(j):return (marks[j],worst[j],mean[j],rates[j,1],-j)
 active=list(range(1,k));held=[j for j in active if both[j]]
 assert held
 def best(where,fn):return max(where,key=fn)
 choices=dict(main=best(held,score),open=best(active,score),streak=best(active,lambda j:(full[j,0],score(j))),top4=best(active,lambda j:(full[j,1],score(j))),ascend=best(active,lambda j:(full[j,2],score(j))),guard=best([j for j in active if forecast[j,1]>=forecast[0,1]],lambda j:(forecast[j,2],forecast[j,1],-j)),reach=best(active,lambda j:(forecast[j,2],forecast[j,1],-j)),static=best(range(4,len(p['atoms'])),score))
 keys=[r[0] for r in rules]
 for label in ('main','guard','reach'):
    j=choices[label]
    _,a,b,h=rules[j]
    choices[label+'_first']=a;choices[label+'_then']=b
    if h:
        tag='M_'+p['atoms'][a][0]+'_'+p['atoms'][b][0]
        if tag in keys:choices[label+'_placebo']=keys.index(tag)
 unique={};row=[]
 for j,h in enumerate(keys):
    key=hashlib.sha256(q[:,:,j].tobytes()).hexdigest()
    row.append([h,unique.setdefault(key,h),*rates[j],*full[j],*half[0,j],*half[1,j],marks[j],worst[j],*forecast[j,:3]])
 table('앞100회선발','코드 첫동일선택 자체확률 합산확률 연속쌍 4등이상 등수향상 앞연속 앞상위 앞향상 뒤연속 뒤상위 뒤향상 최소개선 절반최소 모형자체 모형합산 모형연속',row)
 signal=(diff.min(1)>0)
 summary=dict(cases=k,unique=len(unique),up=signal.sum(),protected=both.sum(),all=(signal&both).sum())
 proof=['선발등록.json','선발완료.json','결과/앞100회선발.csv','rounds/actions','rounds/signatures','rounds/rates','rounds/grades']
 save(out/'선정확정.json',dict(when=time.time(),counts=summary,choices=choices,labels={q:keys[j] for q,j in choices.items()},ids=list(dict.fromkeys([*choices.values(),0,1,2,3])),proof={s:sha(s) for s in proof},train=100,seeds=71))
 print(summary,{q:keys[j] for q,j in choices.items()},int(time.time()),flush=True)
if __name__=='__main__':
 wait('선발완료.json',365)
 run()
