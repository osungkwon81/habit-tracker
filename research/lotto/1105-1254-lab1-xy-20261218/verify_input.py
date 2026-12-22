from jobs import *
def independent(tags):
    folder=Path('proof')/tags
    folder.mkdir(parents=True,exist_ok=False)
    for i in range(2):
        _,r=source(i)
        blocks=[r]
        for t in tags:blocks.append(load(t,i)['options'])
        z=np.concatenate(blocks,axis=2)
        del blocks
        def single(j):
            p=groups[i][j];t=time.time()
            raw=z[j].tobytes()
            stream=np.int32(z.shape[2]).tobytes()+raw
            qty=int(subprocess.check_output(['./verify',str(p)],input=stream))
            if p%10==1:print(tags,p,qty,round(time.time()-t,2),int(time.time()),flush=True)
            return [p,qty,hashlib.sha256(stream).hexdigest()]
        with ThreadPoolExecutor(max_workers=int(sys.argv[2])) as x:items=list(x.map(single,range(len(r))))
        save(folder/f'{i}.json',dict(done=time.time(),tasks=items,sequence=tags,source=sha('verify.cpp'),program=sha('verify'),count=sum(row[1] for row in items)))
        print('checked',tags,i,sum(row[1] for row in items),time.time(),flush=True)
if __name__=='__main__':
    for seq in sys.argv[1].split(','):
        while not all(Path('runs/'+t+'/extra.json').exists() for t in seq):
            if time.time()>1797598230:raise TimeoutError(seq)
            time.sleep(5)
        independent(seq)
