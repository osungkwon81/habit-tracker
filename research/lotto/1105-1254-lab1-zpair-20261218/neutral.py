from zpick import *
import focus as spec,zdiag
from concurrent.futures import ThreadPoolExecutor as Pool
def single(**kwargs):return Pool(max_workers=1)
if __name__=='__main__':
 tag='0'
 save('대조등록.json',dict(when=time.time(),tag=tag,parameters=[3,1,0],selection=False,compare=base[1:]+['main'],aim='H·B 추가 효과와 쌍 보강 효과 분리. 운영 후보 선발에서 제외.'))
 spec.focus[tag]=zdiag.arms[tag]=(3,1,0)
 spec.ThreadPoolExecutor=single
 spec.run(tag)
 for i in range(2):
    runone(tag,i);zdiag.check(tag,i)
 save('대조완료.json',dict(when=time.time()))
