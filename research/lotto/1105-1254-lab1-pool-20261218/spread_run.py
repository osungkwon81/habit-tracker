from output_pool import *
def diagnostic(part):
    src,items,lut,_=combined(part)
    seq=groups[int(part=='extra')];n=len(seq)
    h=selected_h(part,lut,ref+['X-SN10','X-SN01','X-SN02'])
    g=np.ascontiguousarray(items['g'][np.arange(n)[:,None,None],np.arange(150)[None,:,None],h[:,:,3:]])
    del items
    t=truth()
    def one(i):
        b=subprocess.check_output(['./spread',str(seq[i])],input=g[i].tobytes())
        cards=np.frombuffer(b,'<u8').reshape(150,12000)
        assert np.all(np.bitwise_count(cards)==6)
        assert np.all(cards<(1<<45))
        assert np.all(np.diff(np.sort(cards,axis=1),axis=1)>0)
        assert all(set(g[i,j].ravel())<=set(cards[j,:40]) for j in range(150))
        scores=(np.bitwise_count(cards&t[:,0,None])>=3).sum(1)
        return scores,hashlib.sha256(b).hexdigest()
    with ThreadPoolExecutor(max_workers=2) as w:s=list(w.map(one,range(n)))
    y=np.stack([a[0] for a in s])
    archive=dict(mean=y.mean(),sd=y.std(),low=y.min(),high=y.max(),sdByRound=y.mean(0).std(ddof=1),mean50=y[:,100:].mean(),mean100=y[:,50:].mean())
    print(part,archive,time.time(),flush=True)
    return dict(X=summary(part)['raw']['X'],Y=archive,checked=n*150,sha={str(u):a[1] for u,a in zip(seq,s)},wins=y.tolist())
if __name__=='__main__':
    frozen()
    save(result/'원본편차점검.json',dict(source=sha('spread.cpp'),program=sha('spread'),purpose='선발 종료 뒤 최종 X 세 방식과 S10 보존. 미선정 부분을 분산한 진단 전용',main=diagnostic('main'),extra=diagnostic('extra')))
