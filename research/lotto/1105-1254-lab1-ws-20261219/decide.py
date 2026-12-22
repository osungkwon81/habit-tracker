from engine import *
def trained(stage,name):
    p=path(stage)
    d=read(p/(name+'.json'))
    assert d['setup']==sha(p/'설정.json') and d['archive']==sha(p/(name+'.npz'))
    return load_train(p,name)
def decide(stage):
    p=path(stage)
    d=read(p/'설정.json')
    names=['기본','재생성']
    A,B=[trained(stage,s) for s in names]
    w=np.minimum(A['loo'].min(1)/int(A['n']),B['loo'].min(1)/int(B['n']))
    category,score=quality(w);rank=order(w);winner=int(rank[0])
    row=d['rules'][winner]
    def lines():
        for j in rank:
            yield [d['rules'][j][0],category[j],score[j],*w[j],*A['raw'][j],*B['raw'][j],*(A['loo'][j].min(0)),*(B['loo'][j].min(0))]
    write(p/'후보.csv',['설정','조건','비교점수',*['최저'+q for q in metric],*[n+q for n in ['기본','재생성','기본최저차','재생성최저차'] for q in metric]],lines())
    def digest(M):
        v=M['loo']
        pos=(v[:,:,:2]>0).all(-1)
        return dict(n=int(M['n']),reference=M['base'],winner=M['raw'][winner],diff=M['delta'][winner],robust=v[winner],wins=pos.sum(0),winsWS=pos[:,1:].all(-1).sum(),maxima=M['raw'].max(0),unique=len(np.unique(M['sig'])))
    pos=(np.minimum(A['loo'],B['loo'])[:,:,:2]>0).all(-1)
    distinct=len(np.unique(np.stack((A['sig'],B['sig']),axis=-1),axis=0))
    r=dict(stage=stage,when=time.time(),stamp=stamp(),name=d['name'],k=len(rank),jointDistinct=distinct,best=winner,label=row[0],rule=row,quality=score[winner],weak=w[winner],level=category[winner],pass2=(category>0).sum(),pass4=(category==2).sum(),targets=pos.sum(0),ws=pos[:,1:].all(-1).sum(),first=digest(A),second=digest(B),proof={k:sha(p/k) for k in ['설정.json','기본.json','재생성.json','후보.csv','원본완료.json']},program=sha('decide.py'))
    save(p/'점검.json',r)
    print('chosen',stage,row[0],r['k'],r['level'],r['pass2'],r['pass4'],r['targets'],r['ws'],r['weak'],stamp(),flush=True)
def report(stage):
    p=read(path(stage)/'점검.json')
    print(p['label'],p['k'],p['first']['unique'],p['pass2'],p['pass4'],p['ws'],p['targets'],p['name'])
    for field in ['first','second']:
        r=p[field];print(field,r['n'],r['reference'],r['winner'],r['robust'])
if __name__=='__main__':
    k=int(sys.argv[1])
    if len(sys.argv)==2:decide(k)
    report(k)
