from catalog import *
from controls import allrefs
import runpy
tools_seq=runpy.run_path(str(root/'choose.py'),run_name='sequence_ranking')
gates,expected=tools_seq['gates'],tools_seq['expected']
def freeze():
 p=wait(out/'선정확정.json',160)
 for name,h in p['proof'].items():assert sha(name)==h
 return p
def prepare(p):
 cfg=read('선발등록.json')
 rules=cfg['policies'];asm=cfg['atoms']
 ids=p['ids'];keys=names+['통합균등']+[rules[i][0] for i in ids if i>=4]
 s,base=allrefs();fixed=folder('united')
 extra=np.stack([np.fromfile(fixed/f'{k}.random',typ) for k in seeds])
 assert extra.shape==(ns,150)
 prior_ix=[4,2,1,3]
 key_for={j:names[col] for j,col in enumerate(prior_ix)}
 policies0=[['',0,0,0] for _ in range(8)]
 for j in ids:
    if j>=4:
        policies0.append(rules[j]);key_for[j]=rules[j][0]
 menus=np.empty((ns,150,len(keys),2),typ)
 menus[:,:,:7,:]=base[:,:,:,None];menus[:,:,7,:]=extra[:,:,None]
 sel=np.full((ns,150,len(keys),2),255,'u1')
 labels={k:key_for[j] for k,j in p['choices'].items()}
 for h,k in enumerate(seeds):
    fn=fixed/f'{k}.bin'
    assert sha(fn)==read(fixed/f'{k}.json')['exact']
    data=np.fromfile(fn,dataTypeFor(244))['options']
    assert np.array_equal(data[:,:4],base[h][:,prior_ix])
    ix=np.fromfile(f'cases/{k}.ix','u1').reshape(150,len(asm))
    for j,(_,a,b,g) in enumerate(policies0[8:],8):
        sel[h,:,j]=ix[:,[a,b]];menus[h,:,j]=data[np.arange(150)[:,None],sel[h,:,j]]
 for fn,y in [('menu',menus),('indexes',sel)]:
    with open(f'rounds/{fn}.npy','xb') as fp:np.save(fp,y)
 gate=[int(r[3]) for r in policies0]
 meta=dict(when=time.time(),decisions=p['when'],plans=policies0,keys=keys,goals=labels,gates=gate,ids=ids,map=key_for,hashes={k:sha(k) for k in ['rounds/menu.npy','rounds/indexes.npy']})
 save('고정메뉴.json',meta)
 print('frozen',keys,labels,int(time.time()),flush=True)
def loadmenu():
 p=wait('고정메뉴.json',145)
 for name,h in p['hashes'].items():assert sha(name)==h
 return p,np.load('rounds/menu.npy'),np.load('rounds/indexes.npy')
def evaluate(s,m,ix,meta,truth):
 fixed=(np.bitwise_count(s['anchor']&truth[None,:,0,None])>=3).any(-1)
 rnd=gates(s['seed'])
 shape=m.shape[:3]
 action=np.zeros(shape,'u1');hits=np.zeros(shape,'u1')
 active=np.array(meta['gates'])[None,:]
 run=np.zeros_like(hits[:,0]);dry=run.copy();prev=run.copy()
 grades=grade(m['g'].reshape(ns,150,-1,10),truth).reshape(*m.shape,5)
 ranks=((grades>0)*np.arange(1,6,dtype='u1')).max(-1)
 for j in range(150):
    apply=(active==8)&rnd[:,j,None]
    if j:
        apply|=((active==1)&(prev>0))|((active==2)&(prev==1))|((active==3)&(prev>1))|((active==4)&(run>=2))|((active==5)&(dry>=2))|(((active==6)|((active==7)&(prev>0)))&~fixed[:,j-1,None])
    action[:,j]=apply
    prev=np.where(apply,ranks[:,j,:,1],ranks[:,j,:,0])
    hits[:,j]=prev;run=(run+1)*(prev>0);dry=(dry+1)*(prev==0)
 col=tuple(np.ogrid[:ns,:150,:shape[2]])+(action,)
 chosen=m[col];cards=grades[col];which=ix[col]
 p=freeze();k=p['counts']['cases']
 for mode,a in [('grades',hits),('actions',which)]:
    check=np.fromfile('rounds/'+mode,'u1').reshape(71,100,k)
    for q in p['ids']:
        if mode=='actions' and q<4:continue
        z=meta['keys'].index(meta['map'][str(q)])
        assert np.array_equal(check[:,:,q],a[:71,:100,z])
 assert np.array_equal(cards,grade(chosen['g'],truth))
 for i in [0,1]:
    a,b=(0,71) if not i else (71,81);ref=read(prior/'결과'/('요약.json' if not i else '추가요약.json'))['details']
    for j,name in enumerate(prior_names):
        h=ref[name]
        assert np.array_equal(cards[a:b,:,j].sum((0,1)),h['grade'])
        assert np.allclose(chosen['v'][a:b,:,j].mean((0,1))*100/N,h['prob'],atol=1e-10,rtol=0)
        assert (hits[a:b,:,j]>0).sum()==h['bins']['최근150']['h']
 with open('rounds/actual.npz','xb') as fp:
    np.savez_compressed(fp,h=hits,c=cards,f=fixed,v=chosen['v'],action=action,src=which)
 save('실측완료.json',dict(when=time.time(),sha=sha('rounds/actual.npz'),seeds=seeds,draw=sha(cov/'draws.tsv')))
def actual():
 p=wait('실측완료.json',140);assert sha('rounds/actual.npz')==p['sha']
 return np.load('rounds/actual.npz')
def run_stats(h,f,levels,vals,used):
 n,t,k=h.shape;hit=h>0
 streak=hit[:,1:]&hit[:,:-1];up=(h[:,1:]>h[:,:-1])&hit[:,:-1];high=h>=2
 triple=streak[:,1:]&streak[:,:-1]
 row=np.zeros_like(h[:,0]);best=row.copy();sequences=best.copy()
 for j in range(t):
    row=(row+1)*hit[:,j];best=np.maximum(best,row);sequences+=(row==2)
 own=hit.mean((0,1))*100
 sole=(hit&~f[:,:,None]).sum((0,1))/n;allwin=(hit|f[:,:,None]).mean((0,1))*100
 return dict(own=own,solo=sole,joint=allwin,pairs=streak.sum((0,1))/n,starts=sequences.mean(0),triple=triple.sum((0,1))/n,streak=best.mean(0),longest=best.max(0),high=high.sum((0,1))/n,better=up.sum((0,1))/n,
             consecutive_rate=100*streak.sum((0,1))/np.maximum(1,hit[:,:-1].sum((0,1))),grade=levels.sum((0,1)),pr=vals.mean((0,1))*100/N,games=levels.sum(-1).mean((0,1))*10,after=(used>0).sum((0,1))/n,
             first4=((h[:,:-1]==1)&(h[:,1:]>1)).sum((0,1))/n)
windows=[('최근150',0,150),('최근100',50,150),('최근50',100,150),('앞100',0,100),('초기50',0,50),('중기50',50,100)]
def stats(meta):
 u=actual();keys=meta['keys'];proof=freeze()
 for lo,hi,tag in [(0,71,''),(71,81,'추가')]:
    detail={k:{} for k in keys};ranges=[];solo=[]
    for label,a,b in windows:
        args=[u[m][lo:hi,a:b] for m in ['h','f','c','v','action']]
        s=run_stats(*args)
        for j,k in enumerate(keys):
            item={m:v[j] for m,v in s.items()}
            detail[k][label]=item
            ranges.append([k,label,*[item[m] for m in ['own','solo','joint','pairs','starts','triple','streak','longest','high','better','consecutive_rate','games','after','first4']],*item['pr'],*item['grade']])
    for j,k in enumerate(keys):
      for seed,h,f in zip(seeds[lo:hi],u['h'][lo:hi,:,j],u['f'][lo:hi]):
        win=h>0;seq=win[1:]&win[:-1];up=(h[1:]>h[:-1])&win[:-1]
        aslist=lambda yes:' '.join(map(str,np.flatnonzero(yes)+1105))
        solo.append([k,seed,aslist(win&~f),aslist(win),aslist(h>=2),aslist(np.r_[False,seq]),aslist(np.r_[False,up])])
    table(tag+'실측','방식 구간 자체적중률 단독회차 합산적중률 연속쌍 연속구간수 삼연속 최장평균 최장최대 상위회차 등수향상 직후적중률 게임당적중률 전환회차 5등후상위 자체확률 합산확률 5등 4등 3등 2등 1등',ranges)
    table(tag+'회차목록','방식 시드 단독 당첨 4등이상 연속적중끝회차 등수향상회차',solo)
    save(out/(tag+'실측.json'),dict(when=time.time(),details=detail,choices=meta['goals'],seeds=hi-lo))
 print('observed',time.time(),flush=True)
if __name__=='__main__':
 p=freeze();meta,m,ix=loadmenu();s,_=allrefs()
 evaluate(s,m,ix,meta,rowdata());stats(meta)
