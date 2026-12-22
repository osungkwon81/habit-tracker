from deliver import *
def inspect():
    names=['기존 M021','가중치 1500·3장','고정 6장','M021 한 장 교체','M021 최대 10회']
    rows=[['시드','방식','5등 이상 확률%','두 장 이상 확률%','기존만 적중%','변경만 적중%','기존만 실제','변경만 실제']]
    history=[]
    assert labels[15]=='가중치 1500·3장'
    for p in (2,94):
        z=np.load(HERE/f'x{p}-guard.npz');q=np.load(HERE/f'x{p}-exchange.npz')
        def stack(k):return np.concatenate([z[k][:253,[5,15,6]],q[k][:253,[0,3]]],axis=1)
        src=WORK/f'conditional{p}'
        stack('games').tofile(src)
        dst=src.with_suffix('.cnt')
        subprocess.run([WORK/'paircheck',src,dst,str(len(names))],check=True)
        counts=np.fromfile(dst,'i4').reshape(253,len(names),15)
        assert np.all(counts[:,:,:11].sum(-1)==D)
        assert np.all(counts[:,:,11:].sum(-1)==D)
        assert np.all(counts[:,:,:11]@np.arange(11)==1941300)
        assert np.array_equal(D-counts[:,:,0],stack('fair'))
        assert np.all(counts[:,:,13:].sum(-1)==stack('fair')[:,0,None])
        assert np.array_equal(counts[:,:,12::2].sum(-1),stack('fair'))
        hits=(stack('grades')>0).any(-1)
        for j,title in enumerate(names):
            m=counts[:,j].mean(0)*100/D
            a,b=hits[:,0],hits[:,j]
            rows.append([p,title,100-m[0],100-m[0]-m[1],m[13],m[12],int((a&~b).sum()),int((b&~a).sum())])
        history.append(counts)
        print(p,'all checked',time.strftime('%H:%M:%S'),flush=True)
    save('conditional',bins=np.stack(history),names=names)
    rows_csv('추가전수대조',rows)
if __name__=='__main__':inspect()
