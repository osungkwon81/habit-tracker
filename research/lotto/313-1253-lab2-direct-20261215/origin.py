from stats import *
work=Path(sys.argv[1])
freeze('origin-lock.json',{},['origin.sha256','origin.py','origin.cpp','출처비교.md',work/'origin',work/'area.hpp'])
record=np.dtype([('ix','<u2',(10,)),('area','<i4',(3,))])
names=[f'기존{q}-{m}' for q in (0,2,5,8,10) for m in 'UV']
last=0
for p in range(13,73):
    blocks=getblocks(p)
    if not blocks:break
    tags=[e['block'] for e in blocks]
    subprocess.run([work/'origin',work],input='\n'.join(tags)+'\n',text=True,check=True)
    rows=[]
    for e in blocks:
        src,ix=rawidx(work,e)
        info=np.fromfile(work/('origin-'+e['block']+'.dat'),dtype=record).reshape(len(src),10)
        picks=info['ix']
        assert np.all(np.diff(np.sort(picks,axis=-1).astype(int),axis=-1)>0)
        membership=np.zeros((len(src),12000),int)
        index=np.arange(len(src))[:,None]
        membership[index,src['src']]=1
        assert np.all(membership[index[:,None],picks].sum(-1)==np.repeat([0,2,5,8,10],2))
        result=grade(src['m'],src['r'])
        rows.append((picks,info['area'],counts(result[index[:,None],picks])))
    obj={k:np.concatenate(v) for k,v in zip(('picks','area','grades'),zip(*rows))}
    with Path(f'results/origin-{p:02d}.npz').open('xb') as f:np.savez_compressed(f,**obj)
    print(now(),p,flush=True);last=p
header=[['구간','방법','묶음','당첨 묶음','적중률%','당첨 게임','4등 이상','5등','4등','3등','2등','1등','실제 조합의 이론 5등 이상%','4등 이상%','3등 이상%','현행과 적중률 차이%p','95% 하한','95% 상한']]
grade_parts=[];area_parts=[];current=[]
for p in range(13,last+1):
    with np.load(f'results/origin-{p:02d}.npz') as f:
        grade_parts.append(f['grades']);area_parts.append(f['area'])
    current.append(scored(p)['final'][:,APP])
out={}
for tag,s in [('비교',slice(0,24)),('추가',slice(24,None)),('합산',slice(None))]:
    g=np.stack(grade_parts[s]);a=np.stack(area_parts[s]);v=np.stack(current[s])
    out[tag]={}
    for j,nm in enumerate(names):
        y=summary(g[:,:,j]);y.update(fair=(a[:,:,j].mean((0,1))/81450.6).tolist(),vs_app=confidence(g[:,:,j],v))
        c=y['vs_app']['hit']
        header.append([tag,nm,y['trials'],y['hits'],y['pct'],y['games'],y['upper'],*y['grades'],*y['fair'],c['delta'],*c['ci']])
        out[tag][nm]=y
table('출처별-10게임',header)
save('origin-done.json',dict(time=now(),last=last,out=out))
