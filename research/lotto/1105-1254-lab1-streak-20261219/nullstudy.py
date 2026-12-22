from observed import *
def trial():
 summary=freeze();n=len(atoms());k=len(policies());count=512
 primary=summary['choices']['main']
 obs=read(out/'실측.json')['details']
 q=obs[summary['labels']['main']]['최근50'];d=obs[z]['최근50']
 target=np.rint([(q[f]-d[f])*71 for f in ['pairs','high','better']]).astype(int)
 save('선택편향계획.json',dict(when=time.time(),size=count,salt='0x15A8DD2FA028A230 ^ (1+trial)*0xBA9EC14DE26BF435',trainingEcho=[-1,5277,412,1171,8,326,87,9,339,91,18],target=target,files={s:sha(s) for s in ['null.cpp','null','nullstudy.py','선발등록.json','결과/선정확정.json']}))
 stamps=[]
 for j in range(0,count,32):
    result=subprocess.check_output(['./null',str(j),str(j+32),str(n),str(k)],text=True)
    tests=np.asarray([list(map(int,row.split())) for row in result.splitlines()])
    assert tests.shape==(32,19) and np.array_equal(tests[:,0],np.arange(j,j+32))
    stamps.append(tests);print(j+32,int(time.time()),flush=True)
 stats=np.concatenate(stamps)
 table('선택반복','번호 주후보순번 세지표개선 확률유지 동시통과 앞Z연속 앞Z상위 앞Z향상 앞신규연속 앞신규상위 앞신규향상 뒤Z연속 뒤Z상위 뒤Z향상 뒤신규연속 뒤신규상위 뒤신규향상 뒤Z당첨 뒤신규당첨',stats.tolist())
 train=stats[:,8:11]-stats[:,5:8];last=stats[:,14:17]-stats[:,11:14]
 save(out/'선택반복.json',dict(when=time.time(),count=count,any=(stats[:,4]>0).sum(),median=np.median(stats[:,4]),above=(stats[:,4]>=summary['counts']['all']).sum(),first=train.mean(0)/71,later=last.mean(0)/71,lo=np.quantile(last,.025,axis=0)/71,hi=np.quantile(last,.975,axis=0)/71,
         both=(last.min(1)>0).sum(),held=(last>=target).all(1).sum(),target=target,individual=(last>=target).sum(0)))
if __name__=='__main__':trial()
