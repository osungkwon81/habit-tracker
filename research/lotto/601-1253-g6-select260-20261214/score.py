from replay import *
import zipfile
M=504
schema=np.dtype([('ids','<u2',260),('k','<u2',10),('fair','<i4')])
assert schema.itemsize==544
signal=['종합','빈도와 번호쌍','홀짝·합계·구간','끝수·번호대·직전','미출현 간격','장단기 역방향','최근 16회','최근 156회','저빈도','간격 7회 근접','잦은 번호쌍','드문 번호쌍','과거 세 번호 동시 출현','과거 세 번호 미출현','직전과 유사한 회차 다음 번호','직전과 겹친 회차 다음 흐름','핵심·미출현 구성 유사 회차 다음 번호','최근 이웃 번호','16회와 52회 추세 차이','개별 빈도 보정 번호쌍','원본에서 드문 세 번호','비전형적 구성','빈도·간격 그룹 균형','드문 합계·홀짝·직전 조합']
individual=['상위 260개','10개 묶음당 최대 1개','상위 1560개에서 구간별 추출','전체 순위 구간별 추출','핵심 번호 개수별 할당','같은 합계대·홀짝·직전 유형 제한','양 끝 각 130개','상위 100개와 나머지 구간별 160개','T3 앞 80개 유지','T3 앞 150개 유지','T3 앞 210개 유지','T3 앞 240개 유지']
bundle=['묶음 총점','묶음 최저점 보완','묶음 최고점 강조','양 끝 묶음 각 13개','T3 18묶음 유지','묶음 간 번호 반복 억제']
balance=['상위 2080개에서 번호 반복 억제','전체에서 번호쌍 반복 억제','상위 2080개에서 세 번호 반복 억제','전체에서 세 번호 반복 억제']
def catalog():
    data=[['T3','기준','기존','종합점수 상위 26묶음'],['U260','대조','균등','시드 고정 비복원 추출']]
    for code,types,methods,desc in [('I',range(24),individual,'개별'),('P',[23,1,2,3,4,5,8,10,12,14,18,20],bundle,'묶음'),('D',[0,1,2,3,5,7,10,13,14,19,20,23],balance,'분산')]:
        for k in types:
            for j,method in enumerate(methods):data.append([f'{code}{k:02d}-{j+1:02d}',desc,signal[k],method])
    for t,mode in enumerate(['종합점수 순서','고정 난수 순서']):
        for j in range(47):data.append([f'X{t}-{j+1:02d}','구간진단',mode,str(j+1)+'번째 구간'])
    assert len(data)==M
    return data
CAT=catalog()
names=[v[0] for v in CAT]
def dataset(tag,p):
    k,a,b,_=EXT[tag]
    q=work(tag,p)
    n=b-a+1
    x=np.memmap(q.with_suffix('.idx'),schema,mode='r',shape=(n,M))
    d=np.memmap(q.with_suffix('.bank'),'<u8',mode='r',shape=(n,12000))
    return x,d,np.arange(a,b+1),slice((p-k)*n,(p+1-k)*n)
def load_old(tag):
    a=np.load(PARENT/(tag+'-guard.npz'))
    d=np.load(PARENT/(tag+'.npz'))
    return dict(games=a['games'][:,15],grades=a['grades'][:,15],fair=a['fair'][:,15],sub=d['sub'][:,0,0],rounds=d['rounds'])
def verify(tag,p,o):
    path=work(tag,p)
    t=time.monotonic()
    ready=HERE/f'selected-{tag}-{p}.json'
    while not ready.exists() or ready.stat().st_size<100:
        if time.monotonic()-t>1150:raise TimeoutError(str(ready))
        time.sleep(2)
    assert digest(path.with_suffix('.idx'))==json.loads(ready.read_text())['hash']
    pool=np.load(HERE/f'pool-{tag}-{p}.npz')
    x,d,r,s=dataset(tag,p)
    assert np.array_equal(r,o['rounds'][s])
    raw=results(d,r);assert np.array_equal(num(raw),pool['raw'])
    k=x['k']
    assert k.max()<260 and x['ids'].max()<12000
    assert (np.diff(np.sort(k),axis=-1)>0).all()
    ids=np.take_along_axis(x['ids'],k,axis=-1)
    ix=np.arange(len(d))[:,None,None]
    g=d[ix,ids];grades=results(g,r).astype('u1')
    assert np.array_equal(g[:,0],o['games'][s])
    assert np.array_equal(grades[:,0],o['grades'][s])
    assert np.array_equal(x['fair'][:,0],o['fair'][s])
    counts=np.empty((len(d),M,5),'u2')
    kept=np.empty((len(d),M),'u2')
    for i in range(0,len(d),16):
        z=slice(i,i+16)
        q=x['ids'][z];hits=raw[ix[z],q]
        counts[z]=num(hits)
        member=np.zeros((len(q),12000),np.bool_)
        member[np.arange(len(q))[:,None],q[:,0]]=True
        kept[z]=member[np.arange(len(q))[:,None,None],q].sum(-1)
        for j in [410,457]:
            assert (counts[z,j:j+47].sum(1)>=pool['raw'][z]).all()
    assert np.array_equal(counts[:,0],o['sub'][s])
    assert (counts<=pool['raw'][:,None,:]).all() and (num(grades)<=counts).all()
    assert np.all(kept[:,0]==260)
    size=np.bitwise_count(np.bitwise_or.reduce(g,axis=-1))
    matches=np.bitwise_count(g&np.bitwise_or.reduce(np.left_shift(np.uint64(1),DRAWS[r-1,1:7].astype('u8')-1),axis=1)[:,None,None]).sum(-1).astype('u1')
    save(f'score-{tag}-{p}',grades=grades,counts=counts,fair=x['fair'],win=pool['raw'],ids=ids,kept=kept,rounds=r,size=size,match=matches)
    print('scored',tag,p,'T3 matches',len(g),'×',M,now(),flush=True)
def read_items(tags,fields):
    values=defaultdict(list)
    for t,p in pairs(tags):
        with np.load(HERE/f'score-{t}-{p}.npz') as v:
            for k in fields:values[k].append(v[k])
    return {k:np.concatenate(x) for k,x in values.items()}

def freeze():
    z=read_items(['learn'],['rounds','grades','counts','win'])
    tables=[['구간','이름','후보1등','후보3등이상','후보4등이상','최종 당첨묶음','묶음수']]
    groups=[list(range(2,410)) for _ in range(3)]
    stages=[]
    def rank(data,case,cols):
        high,mid,low,hit=data
        if case==0:return sorted(cols,key=lambda j:(-high[j],-hit[j],-mid[j],-low[j],j))
        if case==1:return sorted(cols,key=lambda j:(-hit[j],-mid[j],-low[j],j))
        def key(j):
            rank=sum(int((d[cols]>d[j]).sum()) for d in [mid,hit])
            return rank,-hit[j],-low[j],j
        return sorted(cols,key=key)
    for i,subset in enumerate([z['rounds']<=900,z['rounds']>900]):
        x=z['counts'][subset].sum(0).astype('i8')
        hit=(z['grades'][subset]>0).any(-1).sum(0).astype('i8')
        vals=(x[:,4],x[:,2:].sum(1),x[:,1:].sum(1),hit)
        groups=[rank(vals,j,col)[:10 if i==0 else 1] for j,col in enumerate(groups)]
        for j in range(410):tables.append([['601~900','901~1000'][i],names[j],*[int(d[j]) for d in vals],int(subset.sum())])
        stages.append(groups)
    won=[g[0] for g in groups]
    rows('사전선발',tables)
    put('freeze.json',dict(time=now(),shortlist=stages[0],selected=won,labels=[names[j] for j in won],files={k:digest(HERE/k) for k in ['score.py','selection-lock.json','설계.md','사전선발.csv','설정목록.csv',*[f'score-learn-{p}.npz' for p in range(2,6)]]}))
    print('selected',[names[j] for j in won],'G6 jackpot in design',z['win'][:,-1].sum(),now())
def lock():
    a=json.loads((HERE/'freeze.json').read_text())
    for n,h in a['files'].items():assert digest(HERE/n)==h
    return a['selected']
if __name__=='__main__':
    design=sys.argv[2]=='design'
    if design:rows('설정목록',[['이름','유형','점수','260개 선정'],*CAT])
    else:lock()
    for tag in (['learn'] if design else TAGS[1:]):
        o=load_old(tag)
        for _,p in pairs([tag]):verify(tag,p,o)
    if design:freeze()
