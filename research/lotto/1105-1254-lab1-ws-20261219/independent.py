from finalscore import *
def numeric():
    lock=decision()
    proof=read(out/'검산완료.json')
    assert sha(out/'최종선택.npz')==proof['file']
    with np.load(out/'최종선택.npz') as file:
        g=file['card'].copy();vals=file['h'].copy();grades=file['c'].copy();anchor=file['fixed'].copy()
    names=proof['labels']
    assert len(names)==11
    proofrows=[];rolls=[]
    raw=np.loadtxt(o.cov/'draws.tsv',dtype='i4')[-150:]
    assert np.array_equal(raw[:,0],np.arange(1105,1255))
    ref=np.empty_like(grades);ref.fill(0)
    for t,row in enumerate(raw):
        w=set(map(int,row[1:7]));bonus=int(row[7])
        assert len(w)==6 and bonus not in w
        memo={}
        for i,b in enumerate(g[:,t].tolist()):
            for j,hand in enumerate(b):
                assert len(set(hand))==10
                result=ref[i,t,j]
                for entry in hand:
                    if entry not in memo:
                        p=set()
                        x=entry
                        while x:
                            low=x&-x;p.add(low.bit_length());x-=low
                        assert len(p)==6 and min(p)>=1 and max(p)<=45
                        hits=len(p&w)
                        grade=(1 if hits==6 else 2 if hits==5 and bonus in p else 3 if hits==5 else 4 if hits==4 else 5 if hits==3 else 0)
                        memo[entry]=grade
                    grade=memo[entry]
                    if grade:result[5-grade]+=1
    assert np.array_equal(ref,grades)
    high=np.zeros_like(vals)
    for i in range(5):high[ref[:,:,:,i]>0]=i+1
    assert np.array_equal(high,vals)
    def query(y):
        h=y>0
        count1=(h[:,:-1]&h[:,1:]).sum((0,1))
        count2=(y>=2).sum((0,1))
        count3=(h[:,:-1]&(y[:,1:]>y[:,:-1])).sum((0,1))
        count4=h.sum((0,1))
        return np.stack([count1,count2,count3,count4],1)
    for label,sec in [('기본',slice(0,71)),('추가',slice(71,81))]:
        data=read(out/(label+'성적.json'))
        for title,l,r in periods[:3]:
            y=high[sec,l:r]
            n,t=y.shape[:2]
            grade=ref[sec,l:r].sum((0,1))
            counts=query(y)
            for j,k in enumerate(names):
                line=data['details'][k][title]
                assert np.array_equal(line['totals'],counts[j]) and np.array_equal(grade[j],line['grade'])
                assert abs(100*counts[j,3]/(n*t)-line['own'])<1e-10
            for size in [1,5,10]:
                scenarios=[]
                for j in range(t-size+1):
                    partial=y.copy()
                    partial[:,j:j+size]=0
                    scenarios.append(query(partial))
                totals=np.stack(scenarios)
                for ix1 in range(3,9):
                    for ix2 in range(3):
                        dif=totals[:,ix1]-totals[:,ix2]
                        D=data['versus'][names[ix1]][title][names[ix2]]
                        if size==1:
                            assert np.array_equal(dif.min(0),D['low'])
                            assert np.array_equal(dif[114-l],D['ex1219'])
                            assert np.array_equal(dif.argmax(0).shape,(4,)) and int((dif[:,:2]>0).all(1).sum())==D['full']
                        rolls.append([label,title,names[ix1],names[ix2],size,len(scenarios),*(dif>0).sum(0),*(dif.min(0)),(dif[:,:2]>0).all(1).sum()])
            for j,name in enumerate(names):
                for u in range(3):
                    flags=cells(y[:,:,j]).sum(1,dtype=int)-cells(y[:,:,u]).sum(1,dtype=int)
                    for h,score in enumerate(metric):
                        x=flags[:,h]
                        proofrows.append([label,title,name,names[u],score,(x>0).sum(),(x==0).sum(),(x<0).sum(),np.median(x)])
    write(out/'기간제외비교.csv',['시드','기간','후보','기준','제외길이','가능기간',*['우세'+v for v in metric],*['최저'+v for v in metric],'핵심우세'],rolls)
    write(out/'시드별비교.csv','시드 기간 후보 기준 항목 앞섬 동일 뒤처짐 차이중앙값',proofrows)
    save(out/'독립집계.json',dict(when=time.time(),script=sha('independent.py'),scope='원래 공개 추첨 150개, 보너스와 번호 집합으로 등수 재판정. 독립적인 미래 회차는 아님.',games=g.size,chosen=6*81*150*10,sources=sha(o.cov/'draws.tsv'),latest=sha(out/'최종선택.npz'),ranks=fingerprint(ref),cases=len(rolls)))
    print('checked',g.size,stamp(),flush=True)
if __name__=='__main__':numeric()
