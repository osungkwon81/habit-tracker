from metrics import *
rows=[['그룹','하한','원형 유지 가능 장수','묶음','비율%','평균 가능 장수','동시 개선 가능']]
for key in ['main','extra']:
 seq,x,v,g,same=inputs(key)
 for i in [4,2,3]:
  valid=(v>=v[:,:,i:i+1]).all(-1);valid[:,:,0]=False
  maxret=np.where(valid,same,-1).max(-1)
  better=(v>v[:,:,i:i+1]).all(-1)&valid
  for target in [10,9,8,7,6,5,4,3,2,1,0]:
   rows.append([key,pool[i],target,(maxret>=target).sum(),(maxret>=target).mean()*100,maxret.mean(),(better&(same>=target)).any(-1).sum()])
  print(key,pool[i],maxret.mean(),np.bincount(maxret.ravel()),flush=True)
 with np.load(key+'.npz') as f:
  z=f['area'];sel=f['pick']
 for k in ['S72','B72','L72','L73']:
  ix=names.index(k);o=z[:,:,ix];u=same[np.arange(len(seq))[:,None],np.arange(150)[None,:],sel[:,:,ix]]
  print(key,k, np.bincount(u.ravel()),(o>=v[:,:,4]).all(-1).sum(),(o>v[:,:,3]).all(-1).sum(),(o<v[:,:,3]).any(-1).sum(),(o>=v[:,:,2]).all(-1).sum())
write('보존가능범위',rows)
