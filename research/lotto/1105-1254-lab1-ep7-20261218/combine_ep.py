from balance_ep import *
def picks():
    main=read(result/'선발확정.json')['chosen']
    supp=read(result/'보조선발.json')['chosen']
    return main,supp
def tests():
    a,b=picks()
    return list(dict.fromkeys(base+[a['main'],b['main'],a['joint'],b['joint'],a['both'],a['held'],b['held']]))
def extract(part,labels):
    assert len(set(labels))==len(labels)
    keys,h,rows,p=compiled('OXW',part)
    first={k:h[:,:,keys.index(k)].copy() for k in labels if k in keys}
    del h
    keys,h,rows,p=load_more(part)
    for k in labels:
        if k not in first:first[k]=h[:,:,keys.index(k)].copy()
    return np.stack([first[k] for k in labels],axis=2)
def all_data(part):
    suf='추가' if part=='extra' else ''
    a=read(result/(suf+'요약.json'))['data']
    b=read(result/('보조'+suf+'요약.json'))['data']
    for k in base:
        for key in ('bins','up','carry','mean','same'):assert a[k][key]==b[k][key]
    return {**b,**a}
