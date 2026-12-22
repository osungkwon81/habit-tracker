from decide import *
def record(n,decision):
    p=path(n);d=read(p/'점검.json')
    assert d['when']<time.time()
    res={k:sha(p/k) for k in ['점검.json','번호공유.csv','제외진단.csv','기본검산.json','재생성검산.json','교차.json']}
    res['reserve']=sha(path(n+10)/'원본완료.json')
    save(p/'판단.json',dict(stamp=stamp(),when=time.time(),target=start+n*1800,decision=decision,level=d['level'],count=d['k'],id=d['label'],reason=d['weak'],proof=res))
    print('recorded',n,stamp(),d['label'],d['k'])
if __name__=='__main__':record(int(sys.argv[1]),sys.argv[2])
