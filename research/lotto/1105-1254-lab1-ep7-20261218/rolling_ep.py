from join_ep import *
import csv
def check():
    keys=focus()+[choices()[0]['held']]
    rows=[];windows=[];prefix=[]
    with open(result/'핵심회차별.csv',encoding='utf-8-sig') as f:data=list(csv.reader(f))[1:]
    for label,count in [('기본',71),('추가',10)]:
        for key in keys:
            a=[r for r in data if r[:2]==[label,key]]
            assert [int(r[2]) for r in a]==list(range(1105,1255))
            area=np.array([r[3:5] for r in a],float)*N*count/100
            assert abs(area-np.rint(area)).max()<1e-4
            y=np.rint(area).astype('i8')
            history=np.vstack((np.zeros(2,'i8'),y.cumsum(0)))
            for w in [20,30,40,50]:
                raw=history[w:]-history[:-w]
                k=151-3*w
                span=np.stack([raw[w*j:w*j+k] for j in range(3)],axis=1)
                delta=np.diff(span,axis=1)
                units=delta*100/(N*count*w)
                rising=(delta>0).all(1)
                both=rising.all(-1)
                recent=(delta[:,1,:]<0).all(1)
                rows.append([label,key,w,k,*rising.sum(0),both.sum(),recent.sum(),int(both[-1]),*units[-1,1]])
                for i in range(k):
                    windows.append([label,key,w,1105+i,1104+i+3*w,*units[i].ravel(),int(both[i])])
            den=np.arange(1,151)
            up=(history[1:]*den[:,None])
            cum=history[1:]*100/(N*count*den[:,None])
            delta=history[2:]*den[:-1,None]-history[1:-1]*den[1:,None]
            prefix.append([label,key,*cum[49],*cum[99],*cum[-1],int((delta>0).all(-1).sum()),int((delta<0).all(-1).sum())])
    write('분할민감도',[['구분','방식','구간길이','나누는방법','자체연속상승','합산연속상승','연속동시상승','최근동시하락','마지막기간연속동시상승','끝구간자체변화%p','끝구간합산변화%p']]+rows)
    write('이동구간별변화',[['구분','방식','구간길이','시작','끝','첫변화자체%p','첫변화합산%p','둘째변화자체%p','둘째변화합산%p','연속동시상승']]+windows)
    write('누적확률변화',[['구분','방식','첫50자체%','첫50합산%','첫100자체%','첫100합산%','전체자체%','전체합산%','누적동시상승','누적동시하락']]+prefix)
    print([r[:9] for r in rows if r[0]=='기본' and r[1]=='W-F7-A01'])
if __name__=='__main__':check()
