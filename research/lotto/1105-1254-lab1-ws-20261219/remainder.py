from ws import *
rest=[s for s in seeds[:71] if s not in jobs]
idx=[seeds.index(s) for s in rest]
def reserve(k):
    assert len(rest)==21 and sorted(jobs+rest)==seeds
    p=read('등록.json')
    for name,h in p['proof'].items():assert sha(name)==h
    stage=10+k;dest=path(stage)
    dest.mkdir()
    tag=f'w{stage}';salt=p['fresh'][k-1]
    families='wheel repair forge steps crest united'.split()
    save(dest/'원본등록.json',dict(time=time.time(),salt=salt,jobs=rest,hold=True,source=sha('remainder.py'),parent=k,scope='미사용 21시드의 원본을 앞 50개와 같은 난수 조건으로 만든다. 선발에 쓰지 않는다. 모든 대표 고정 후에만 결과를 채점하고, 기본 71개 전체의 새 원본 민감도를 밝힌다.'))
    for f in families:(Path('work')/(tag+f)).mkdir()
    def task(key):
        proof={}
        for f in families:
            folder=Path('work')/(tag+f)
            raw=subprocess.check_output([str(old/'salts'),str(key),str(home/folder),tag,salt],cwd=o.prev)
            fn=folder/f'{key}.bin';x=np.fromfile(fn,o.dataTypeFor(244 if f=='united' else 48))
            assert len(x)==150 and (x['basis']['qty']==12000).all() and len(raw)==14400000
            proof[f]=dict(hash=sha(fn),pool=hashlib.sha256(raw).hexdigest())
        proof['time']=time.time()
        save(fn.with_suffix('.json'),proof)
        print(k,key,int(time.time()),flush=True)
        return str(key),proof
    with ThreadPoolExecutor(max_workers=5) as pool:allrows=dict(pool.map(task,rest))
    save(dest/'원본완료.json',dict(time=time.time(),files=allrows))
    print('reserve complete',k,stamp(),flush=True)
if __name__=='__main__':reserve(int(sys.argv[1]))
