from areas import *
def alternative(k):
    b=panel(k);d,r=chosen(k);g,h=replay(k,b)
    assert r['proof'][1]['deck']==eng.fingerprint(g)
    sample=np.stack([b.base[:,:,1],b.base[:,:,2],g],2)
    parents,data=cover(sample,4)
    assert (data[:,:,:,1]==113500).all()
    rates=np.concatenate((parents.mean((0,1)),data[:,:,0].mean((0,1))))*100/ws.N
    save(f'cache/alt{k}.json',dict(k=k,name=r['name'],rates=rates,when=time.time(),source=sha('altarea.py'),checker=sha('area'),proof=eng.fingerprint(data)))
    print('done',k,rates.round(4),stamp(),flush=True)
def merge():
    rows=[]
    for j in range(1,11):
        r=read(f'cache/alt{j}.json')
        assert r['source']==sha('altarea.py') and r['checker']==sha('area')
        rows.append([j,r['name'],*r['rates']])
    write(out/'새원본당첨범위.csv','원본 후보 H5 H4 J5 J4 HJ5 HJ4 자체5 자체4 단독5 단독4 상위추가',rows)
if __name__=='__main__':
    for x in sys.argv[1:]:
        if x=='merge':merge()
        else:alternative(int(x))
