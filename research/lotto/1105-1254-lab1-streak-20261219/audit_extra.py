from observed import *
import io
def run():
    info=read('추가시드점검계획.json');seq=info['seeds'];s,_=allrefs();truth=rowdata()
    cfg=read('선발등록.json')
    rules=[t[0] for t in cfg['atoms']]
    def once(k):
        j=seeds.index(k)
        folder0=folder('r3united')
        src=wait(folder0/f'{k}.json',-160);proof=src['proof']
        assert sha(folder0/f'{k}.bin')==proof['united']['hash']
        arr=np.fromfile(folder0/f'{k}.bin',dataTypeFor(244))['options']
        ids=np.fromfile(folder0/f'{k}.ix','u1').reshape(150,-1)
        actions=np.zeros((150,2),'u1')
        hands=np.empty((150,2,10),'u8')
        text=io.StringIO();expected=[]
        for t in range(150):
            own,both=arr[t]['v'].T
            f=max(range(100,148),key=lambda i:(int(own[i]+3*both[i]),int(both[i])))
            g=max((i for i in range(244) if both[i]>=both[0]-4800),key=lambda i:(int(own[i]),int(both[i])))
            assert [f,g]==list(ids[t,[rules.index('FW30'),rules.index('A4800')]])
            anchor=s['anchor'][j,t]
            v=int(s['fixed'][j,t]);a=int(truth[t,0]);b=int(truth[t,1])
            print(k,1105+t,v,2,*anchor,file=text)
            for pos,col in enumerate([f,g]):
                cards=arr[t,col]['g'].tolist()
                print(own[col],both[col],*cards,file=text)
                expected.append([k,1105+t,pos,v,int(own[col]),int(both[col])])
            for pos,opt in enumerate([g if t and actions[t-1,0] else f,g]):
                hand=arr[t,opt]['g'].tolist()
                hands[t,pos]=hand
                for ticket in hand:
                    n=(ticket&a).bit_count()
                    r=5 if n==6 else 3+bool(ticket&b) if n==5 else max(0,n-2)
                    actions[t,pos]=max(actions[t,pos],r)
        result=subprocess.check_output([str(orig/'audit')],input=text.getvalue(),text=True)
        assert [list(map(int,row.split(','))) for row in result.splitlines()]==expected
        top=np.frombuffer(subprocess.check_output(['./upper'],input=hands.tobytes()),'i4').reshape(-1,2)
        assert (top==[113500,2350]).all()
        print(k,int(time.time()),flush=True)
        return actions
    with ThreadPoolExecutor(max_workers=3) as pool:h=np.stack(list(pool.map(once,seq)))
    rec=wait(out/'추가시드점검.json',-160)
    for label,name,source,*stats in rec['rows']:
        if source!='변경' or name not in info['keys'][2:]:continue
        y=h[:,-int(label[2:]):,info['keys'][2:].index(name)]
        result=[((y[:,1:]>0)&(y[:,:-1]>0)).sum()/10,(y>=2).sum()/10,((y[:,1:]>y[:,:-1])&(y[:,:-1]>0)).sum()/10,(y>0).mean()*100]
        assert np.allclose(result,stats[:4],atol=1e-10,rtol=0)
    save(out/'추가시드검산.json',dict(when=time.time(),hash=sha(out/'추가시드점검.json'),count=len(seq)*150*2,sha=hashlib.sha256(h.tobytes()).hexdigest()))
if __name__=='__main__':run()
