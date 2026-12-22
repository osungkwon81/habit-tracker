from refs import *
import math
start=time.monotonic()
f=WORK/'panel2-2.raw'
while not f.exists() or f.stat().st_size<253*16*(96000+8*560):
    if time.monotonic()-start>400:raise TimeoutError(f)
    time.sleep(5)
t=time.monotonic()
out=WORK/'hist'
subprocess.run([WORK/'variance',f,out,'253'],check=True)
pairs=np.fromfile(out,'<i4',7)
freq=np.fromfile(out,'<i8',offset=28).reshape(253,16,7)
assert np.all(freq.sum(-1)==math.comb(12000,2))
assert int(pairs[-1])==sum(math.comb(6,x)*math.comb(39,6-x) for x in range(3,7))
space=math.comb(45,6)
mean=12000*pairs[-1].item()/space
var=mean+2*(freq@pairs)/space-mean**2
assert np.all(var>=0)
save('공정추첨_원본편차',pairs=pairs,freq=freq,mean=mean,var=var)
print('fair mean',mean,'sd',np.round(np.sqrt(var.mean(0)),2).tolist(),'time',round(time.monotonic()-t,2))
