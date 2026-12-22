from extra_check import csvrows
from extra_pick import *
def run(i):
    pre=['','추가'][i]
    old=initial(i)['v'].astype('i8')
    chosen=[r for r in csvrows(pre+'확률변화') if r[0]=='T-P01-60-6'][0]
    mid=float(chosen[-3]);latest=float(chosen[-2]);own=float(chosen[-6])
    ways=['X-SN01','W-F7-S10','N-S910','하한해제']
    start=old[:,100:]
    floor=np.stack([start[:,:,3],start[:,:,1],start[:,:,4],np.zeros_like(start[:,:,3])],axis=2)
    peaks={}
    for tag in menu:
        v=load(tag,i)['options']['v'][:,100:].astype('i8')
        valid=(v[:,:,:,None,:]>=floor[:,:,None,:,:]).all(-1)
        peaks[tag]=np.where(valid,v[:,:,:,None,1],0).max(2)
    peaks['N~T']=np.stack(list(peaks.values())).max(0)
    assert (peaks['T']>0).all()
    limit=read(ext/'전환한계.json')[['main','extra'][i]]
    records=[]
    for tag in ['T','N~T']:
        for j,k in enumerate(ways):
            mx=peaks[tag][:,:,j].mean(1)*100/N
            if tag=='T' and j<3:assert abs(mx.mean()-limit[k]['periods'][-1][1])<1e-10
            records.append([tag,k,mid,latest,mx.mean(),mx.mean()-mid,mx.mean()-latest])
    extended(pre+'최근상한',['원본 유지조건 중간50합산% 최근50합산% 최근50합산최대% 최대와중간차%p 최대와최근차%p'.split()]+records)
    print(pre,[(r[0],r[1],round(r[4],6),round(r[5],6)) for r in records])
if __name__=='__main__':
    for j in (0,1):run(j)
