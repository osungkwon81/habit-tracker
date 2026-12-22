from st_bank import *
families=['M','W','R','F','E','C']
def atoms():
 vals=[(k,-1,0,j,0,0) for j,k in enumerate(['Z','B','H','V'])]
 for g,tag in enumerate(families,-1):
    for word,kind,w in [('A',1,0),('J',2,0),('G',3,30),('P',9,30),('W05',11,5),('W10',11,10),('W15',11,15),('W20',11,20),('W30',11,30),('W60',11,60)]:
        vals.append((tag+word,g,kind,w,0,0))
 for limit in [0,500,1200,2400,4800,8000,12200,18000,24500,36000]:
    for letter,kind in [('A',4),('J',5)]:
        vals.append((letter+str(limit),-1,kind,30,0,limit))
 for h in range(1,13):
    for limit in [500,2500,9500]:vals.append((f'L{h:02d}T{limit}',-1,6,30,h,limit))
    vals.append((f'T{h:02d}',-1,10,20,h,2400))
 for amount in [1,2,3,4,5,7,10]:
    for tag,kind in [('N',7),('K',8)]:vals.append((tag+str(amount),-1,kind,30,0,amount))
 return vals
def policies():
 a=[x[0] for x in atoms()];index={k:i for i,k in enumerate(a)}
 d=[('S_'+k,index[k],index[k],0) for k in a]
 r=['Z','B','V','MG','MP','MJ','MA','MW15','MW30','J0','A0','A2400','A8000','K1','K3','N7']
 t=['MA','MJ','MP','MG','WA','RA','EA','CA','Z','K1','K3','N7','A0','A1200','A4800','A12200','A24500','J0','MW10','MW30','L01T2500','L02T2500','L09T2500','L10T2500']
 for gate,tag in enumerate(['','W','F','U','C','D','J','P','M'],0):
    if not gate:continue
    for first in r:
        for second in (a if gate==1 else t):
            if first!=second:d.append((f'{tag}_{first}_{second}',index[first],index[second],gate))
 for first in a:
    if first not in r:
        for second in ['MA','MJ','A4800','MG','K1','Z']:
            d.append((f'W_{first}_{second}',index[first],index[second],1))
 assert len(set(k for k,*_ in d))==len(d)
 return d
choices=dict(S='항상 동일',W='직전 당첨 뒤',F='직전 최고 5등 뒤',U='직전 4등 이상 뒤',C='직전 2연속 이상 뒤',D='2회 연속 미당첨 뒤',J='직전 다른 두 방식 미당첨 뒤',P='직전 당첨이고 다른 두 방식 미당첨 뒤',M='당첨과 독립적인 고정 확률 전환')
def register():
 a=atoms();p=policies()
 for tag,rows in [('atoms',a),('policies',p)]:
    with open(f'cases/{tag}.txt','x') as fp:
        for k,*v in rows:print(*v,file=fp)
    table('선발조건' if tag=='atoms' else '전환규칙','선발코드 후보군 방식 합산가중치 이력 기준' if tag=='atoms' else '설정 평소 전환후 조건',rows)
 keys=['등록.json','설계.md','선정기준.md','catalog.py','atoms.cpp','atoms','cases/atoms.txt','cases/policies.txt','evaluate.cpp','evaluate','choose.py']
 save('선발등록.json',dict(when=time.time(),atoms=a,policies=p,gates=choices,inputs={k:sha(k) for k in keys}))
 print(len(a),len(p),int(time.time()),flush=True)
def make():
 wait(folder('united')/'done.json',460)
 controls=allrefs()
 with open('state/anchors','xb') as fp:np.ascontiguousarray(controls[0]['anchor']).tofile(fp)
 with open('state/sourceSeeds','xb') as fp:np.ascontiguousarray(controls[0]['seed']).tofile(fp)
 with open('state/train','xb') as fp:np.ascontiguousarray(rowdata()[:100],dtype='u8').tofile(fp)
 def one(seed):
    file=Path(f'cases/{seed}.ix')
    subprocess.run(['./atoms','cases/atoms.txt',str(folder('united')/f'{seed}.bin'),str(file)],check=True)
    ix=np.fromfile(file,'u1').reshape(150,len(atoms()));assert ix.max()<244
    assert np.all(ix[:,:4]==np.arange(4))
    return str(file),sha(file)
 with ThreadPoolExecutor(max_workers=4) as pool:files=dict(pool.map(one,seeds))
 randomfiles=[folder('united')/f'{k}.random' for k in seeds]
 assert all(k.stat().st_size==150*88 for k in randomfiles)
 for fn in ['state/train','state/anchors','state/sourceSeeds',*randomfiles]:files[str(fn)]=sha(fn)
 save('선발완료.json',dict(time=time.time(),files=files))
if __name__=='__main__':register();make()
