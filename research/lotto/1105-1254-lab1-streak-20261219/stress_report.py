from stress import *
def loadgroup(prefix,meta):
 cfg=read('선발등록.json')
 positions=[seeds.index(k) for k in jobs]
 fixed,refs=allrefs()
 profiles=meta['plans']
 files=folder(prefix+'united')
 menus=np.empty((len(jobs),150,len(profiles),2),typ)
 # Exclude random controls generated only in the primary experiment.
 skip=[5,6,7]
 keep=[j for j in range(len(profiles)) if j not in skip]
 gates0=np.array(meta['gates'])[keep]
 for lo,(k,j) in enumerate(zip(jobs,positions)):
    menus[lo,:,:5]=refs[j,:,:5,None]
    fn=files/f'{k}.bin'
    if prefix:
        record=read(fn.with_suffix('.json'))
        assert sha(fn)==record['proof']['united']['hash'] and record['proof']['index']==sha(fn.with_suffix('.ix'))
        for tag in families:assert sha(folder(prefix+tag)/fn.name)==record['proof'][tag]['hash']
    else:assert sha(fn)==read(fn.with_suffix('.json'))['exact']
    data=np.fromfile(fn,dataTypeFor(244))['options']
    assert np.array_equal(data[:,:4],refs[j][:,[4,2,1,3]])
    loc=fn.with_suffix('.ix') if prefix else Path(f'cases/{k}.ix')
    ix=np.fromfile(loc,'u1').reshape(150,len(cfg['atoms']))
    for col,(_,a,b,c) in enumerate(profiles[8:],8):
        menus[lo,:,col]=data[np.arange(150)[:,None],ix[:,[a,b]]]
 menus=menus[:,:,keep]
 labels=[meta['keys'][j] for j in keep];truth=rowdata()
 s=fixed[positions]
 f=(np.bitwise_count(s['anchor']&truth[None,:,0,None])>=3).any(-1)
 g=menus['g'];cards=grade(g.reshape(len(jobs),150,-1,10),truth).reshape(*menus.shape,5)
 # Independently take max over games, never over the count within a grade.
 n=np.bitwise_count(g&truth[None,:,0,None,None,None]);bonus=(g&truth[None,:,1,None,None,None])>0
 outcome=np.where(n<3,0,np.where(n==6,5,np.where(n==5,3+bonus,n-2))).max(-1)
 assert np.array_equal(outcome,((cards>0)*np.arange(1,6)).max(-1))
 shape=outcome.shape[:-1];hit=np.zeros(shape,'u1');action=np.zeros(shape,'u1')
 rnd=gates(s['seed'])
 for j in range(150):
    last=hit[:,j-1] if j else np.zeros_like(hit[:,0])
    ahead=hit[:,j-2] if j>1 else np.zeros_like(last)
    errors=~f[:,j-1,None] if j else np.zeros_like(f[:,0,None])
    go=[False,last>0,last==1,last>=2,(last>0)&(ahead>0),(j>=2)&(last==0)&(ahead==0),errors,errors&(last>0),rnd[:,j,None]]
    for i,m in enumerate(gates0):
        if not m:continue
        a=go[m];action[:,j,i]=a[:,0 if a.shape[1]==1 else i]
    hit[:,j]=np.take_along_axis(outcome[:,j],action[:,j,:,None],axis=-1)[...,0]
 pos=tuple(np.ogrid[:len(jobs),:150,:len(keep)])+(action,)
 choice=menus[pos]
 if not prefix:
    u=actual();assert np.array_equal(hit,u['h'][positions][:,:,keep]) and np.array_equal(action,u['action'][positions][:,:,keep])
 details={k:{} for k in labels}
 for label,a,b in windows:
    d=run_stats(hit[:,a:b],f[:,a:b],cards[pos][:,a:b],choice['v'][:,a:b],action[:,a:b])
    for j,k in enumerate(labels):details[k][label]={word:count[j] for word,count in d.items()}
 return details,choice
def run():
 meta=read('고정메뉴.json')
 frozen=read('난수변경계획.json')
 assert sha(out/'선정확정.json')==frozen['decision']
 results={};rows=[];initial=None;changes={}
 for pre0 in ['',*alts]:
    if pre0:
        for j in jobs:wait(folder(pre0+'united')/f'{j}.json',-400)
    detail,x=loadgroup(pre0,meta)
    if initial is None:initial=x
    p0=pre0 or '초기';results[p0]=detail
    rates=(np.sort(x['g'],axis=-1)!=np.sort(initial['g'],axis=-1)).any(-1).mean((0,1))*100
    changes[p0]=dict(zip(detail,rates))
    for col,(k,r) in enumerate(detail.items()):
        for title,a in r.items():
            rows.append([p0,k,title,rates[col],*a['pr'],a['pairs'],a['high'],a['better'],a['own'],a['joint'],*a['grade']])
    print(p0,meta['goals']['main'],detail[meta['goals']['main']]['최근50']['pairs'],time.time(),flush=True)
 table('난수변경','난수 방식 기간 변경률 자체확률 합산확률 연속쌍 4등이상 등수상승 자체적중 합산적중 5등 4등 3등 2등 1등',rows)
 save(out/'난수변경.json',dict(time=time.time(),seeds=jobs,report=results,change=changes))
if __name__=='__main__':run()
