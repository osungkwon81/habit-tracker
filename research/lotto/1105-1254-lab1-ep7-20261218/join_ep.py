from combine_ep import *
import fuse_ep
def choices():
    return [*picks(),read(result/'직결선발.json')['chosen']]
def focus():
    return list(dict.fromkeys(base+[p['main'] for p in choices()]))
def extended():
    a,b,c=choices()
    return list(dict.fromkeys(focus()+[a['joint'],b['joint'],a['big'],a['held'],a['own'],b['held'],c['held'],c['joint'],c['big']]))
def extract3(part,labels):
    a=[k for k in labels if not k.startswith('D-')]
    h=extract(part,a)
    parts={k:h[:,:,j] for j,k in enumerate(a)}
    ks,h0,_,_=fuse_ep.load_more(part)
    for k in labels:
        if k not in parts:parts[k]=h0[:,:,ks.index(k)]
    return np.stack([parts[k] for k in labels],axis=-1)
def data3(part):
    d=all_data(part)
    suf='추가' if part=='extra' else ''
    other=read(result/('직결'+suf+'요약.json'))['data']
    for k in base:assert other[k]['bins']==d[k]['bins']
    return {**other,**d}
