from ws import *
families=['wheel','repair','forge','steps','crest','united']
def generate(stage):
    p=read('등록.json')
    for k,h in p['proof'].items():assert sha(k)==h
    dest=path(stage)
    tag=f'w{stage}'
    salt=p['fresh'][stage-1]
    dest.mkdir(exist_ok=True)
    save(dest/'원본등록.json',dict(time=time.time(),salt=salt,jobs=jobs,sha=sha('등록.json'),families=families,workers=5))
    for f in families:(Path('work')/(tag+f)).mkdir()
    def one(k):
        t=time.time();proof={}
        for family in families:
            folder=Path('work')/(tag+family)
            raw=subprocess.check_output([str(old/'salts'),str(k),str(home/folder),tag,salt],cwd=o.prev)
            fn=folder/f'{k}.bin'
            a=np.fromfile(fn,o.dataTypeFor(244 if family=='united' else 48))
            assert len(a)==150 and (a['basis']['qty']==12000).all() and len(raw)==14400000
            proof[family]=dict(hash=sha(fn),pool=hashlib.sha256(raw).hexdigest())
        proof['time']=time.time()
        save(fn.with_suffix('.json'),proof)
        print(stage,k,round(time.time()-t,1),int(time.time()),flush=True)
        return str(k),proof
    with ThreadPoolExecutor(max_workers=5) as pool:allrows=dict(pool.map(one,jobs))
    save(dest/'원본완료.json',dict(time=time.time(),files=allrows))
    print('done',stage,stamp(),flush=True)
if __name__=='__main__':generate(int(sys.argv[1]))
