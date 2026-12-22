from statistics_report import *
# Resample draws in contiguous circular blocks to keep adjacent outcomes together.
def check_sensitivity():
    rows=[['시드','방식','기준','항목','블록 크기','평균 차이%p','95% 하한','95% 상한','반복']]
    steps=100000
    for seq,tag in [(mainpanels,'주 실험'),(morepanels,'추가 확인')]:
        grades,pr,*_=readall(seq)
        fixed=grades[:,:,:2].sum((2,3))>0;hits=grades[:,:,2:].sum(-1)>0
        vals=np.stack([hits.mean(0)*100,(hits|fixed[:,:,None]).mean(0)*100,pr[:,:,:,0].mean(0)*factor,pr[:,:,:,1].mean(0)*factor],-1)
        items=[];d=[]
        for m in ['R32','R15','MS']:
            for b in base:
                g=vals[:,allnames.index(m)]-vals[:,allnames.index(b)]
                for j,name in enumerate(['관측 자체','관측 합산','계산 자체','계산 합산']):
                    items.append([tag,m,b,name]);d.append(g[:,j])
        diffs=np.stack(d,-1)
        for size in [5,10]:
            mat=sum(np.roll(diffs,-i,axis=0) for i in range(size))
            gen=np.random.default_rng(61703413+size)
            results=[]
            for n in range(100):
                origins=gen.integers(0,150,size=(1000,150//size))
                results.append(mat[origins].sum(1)/150)
            lo,hi=np.percentile(np.concatenate(results),[2.5,97.5],axis=0)
            for i,c in enumerate(items):
                rows.append(c+[size,round(diffs[:,i].mean(),7),round(lo[i],7),round(hi[i],7),steps])
    writer('연속구간민감도',rows)
if __name__=='__main__':check_sensitivity()
