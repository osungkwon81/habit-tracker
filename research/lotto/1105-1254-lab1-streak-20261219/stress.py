from observed import *
jobs=list(range(2101,2172,8))+[3001,3005,3009]
alts={'r1':'F7BD2AE319D75660','r2':'452821E638D01377'}
families=['wheel','repair','forge','steps','crest','united']
def task(arg):
    prefix,k=arg;salt=alts[prefix]
    t=time.time();proof={}
    for family in families:
        outp=folder(prefix+family);fn=outp/f'{k}.bin'
        raw=subprocess.check_output([str(root/'salts'),str(k),str(root/outp),prefix,salt],cwd=prev)
        a=np.fromfile(fn,dataTypeFor(244 if family=='united' else 48))
        assert len(a)==150 and (a['basis']['qty']==12000).all() and len(raw)==14400000
        proof[family]=dict(hash=sha(fn),pool=hashlib.sha256(raw).hexdigest())
    ix=fn.with_suffix('.ix')
    subprocess.run(['./atoms','cases/atoms.txt',str(fn),str(ix)],check=True)
    proof['index']=sha(ix)
    with fn.with_suffix('.raw').open('xb') as f:f.write(subprocess.check_output([str(prev/'tally')],input=raw,cwd=prev))
    proof['tally']=sha(fn.with_suffix('.raw'))
    save(fn.with_suffix('.json'),dict(time=time.time(),prefix=prefix,key=k,proof=proof))
    print(prefix,k,round(time.time()-t,1),int(time.time()),flush=True)
def main():
 frozen=freeze()
 save('난수변경계획.json',dict(time=time.time(),jobs=jobs,profiles=alts,decision=sha(out/'선정확정.json'),goals=frozen['labels'],files={p:sha(p) for p in ['stress.py','salts','salts.cpp','engine.hpp','atoms','cases/atoms.txt']},limits='회차와 고정 두 방식, 기준 Z와 B·H·V는 유지하고 다섯 가지 교체 원본의 생성 난수만 바꾼다. 12개 시드마다 두 번 달리 생성한다. 별도 후보를 선발하지 않는다.'))
 for prefix in alts:
    for tag in families:folder(prefix+tag).mkdir()
 with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(task,[(pre,k) for pre in alts for k in jobs]))
 save('난수생성완료.json',dict(when=time.time()))
if __name__=='__main__':main()
