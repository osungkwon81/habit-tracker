from deliver import *
# Conditional diagnostic: vary only the 11740 tickets that are not forwarded.
def build_extensions():
    src=WORK/'guard.cpp'
    assert digest(src)==json.loads((HERE/'guard-build.json').read_text())['source']
    code=src.read_text()
    def change(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    change('if(argc!=6)return 2;', 'if(argc!=7)return 2;std::ifstream ext(argv[6],std::ios::binary);')
    change('for(int pass=0;pass<3;pass++){',r'''
        metric->clear(d);
        ext.seekg(std::streamoff(r-a)*288732+192016);
        ext.read((char*)d.data(),sizeof(d));ext.read((char*)&orig,8);assert(ext);
        metric->fill(d);assert(std::abs(metric->variance()-orig)<1e-8);
        for(int pass=0;pass<3;pass++){''')
    change('0x47415244454e4530ull+pass','0x47415244454e4533ull+pass')
    change('{24,72,96}[pass]','{48,72,96}[pass]')
    change('if(p==2 && r%17==0){','{')
    code=code[:code.index('        GuardRecord answer=mix(series);')]+'''        metric->clear(d);
    }
    std::cout.flush();return std::cout?0:4;
}
'''
    out=WORK/'extended-raw.cpp'
    out.write_text(code)
    subprocess.run(['clang++','-mcpu=native','-std=c++17','-O3',out,'-o',WORK/'extra-raw'],check=True)
    with (HERE/'extended-build.json').open('x') as f:json.dump({'src':digest(out),'program':digest(WORK/'extra-raw'),'driver':digest(HERE/'extend_raw.py'),'time':time.strftime('%H:%M:%S')},f)
def extended(item):
    tag,pp=item;p,a,b,_=EXT[tag]
    root=WORK/f'{tag}-{pp}'
    tick=time.monotonic()
    path=root.with_suffix('.grd')
    assert digest(path)==json.loads((HERE/(tag+'-guard-proofs.json')).read_text())[str(pp)]
    out=root.with_suffix('.ext')
    with out.open('xb') as f:subprocess.run([WORK/'extra-raw',WORK/'draws.tsv',root.with_suffix('.raw'),str(pp),str(a),str(b),path],stdout=f,check=True)
    assert out.stat().st_size==3*96008*(b-a+1)
    y=np.memmap(out,dtype=[('g','<u8',12000),('var','<f8')],mode='r',shape=(b-a+1,3))
    init=np.memmap(path,dtype=GDT,mode='r')['raw'][:,2]
    r=np.arange(a,b+1)
    v=y['var'].copy();rr=num(results(y['g'],r))
    assert (np.diff(np.column_stack([init['var'],v]),axis=1)<=0).all()
    x=np.memmap(root.with_suffix('.raw'),dtype=FMT,mode='r').reshape(-1,6)[:,0]
    ix=x['options']['blocks'][:,0]
    def freeze(d):
        return d.reshape(len(r),1200,10)[np.arange(len(r))[:,None],ix]
    fixed=freeze(init['g'])
    for j in range(3):assert np.array_equal(freeze(y['g'][:,j]),fixed)
    print(tag,pp,'time',round(time.monotonic()-tick,2),np.round(np.sqrt(v.mean(0)),3).tolist(),time.strftime('%H:%M:%S'),flush=True)
    return v,rr,digest(out)
if __name__=='__main__':
    build_extensions()
    tasks=[(tag,pp) for tag in [*PRIMARY,*EXTRA] for pp in range(EXT[tag][0],EXT[tag][0]+4)]
    with ThreadPoolExecutor(max_workers=3) as executor:batch=list(executor.map(extended,tasks))
    v,raw,proof=zip(*batch)
    save('extended-var',var=np.stack(v),raw=np.stack(raw),proof=proof,p=[p for _,p in tasks])
    table=[['구간','원본','평균','표준편차','회차별평균 표준편차','공정 추첨 표준편차','하위10%','상위10%','270개 미만 비율%','5등','4등','3등','2등','1등']]
    for label,s in [('기본 24시드',slice(24)),('추가 8시드',slice(24,None))]:
        for i in range(3):
            w=np.stack(raw)[s,:,i,:]
            h=w.sum(-1)
            row=[label,'G'+str(4+i),h.mean(),h.std(ddof=1),h.mean(0).std(ddof=1),np.sqrt(np.stack(v)[s,:,i].mean()),*np.quantile(h,[.1,.9]),(h<270).mean()*100,*w.sum((0,1)).tolist()]
            table.append(row);print(row,flush=True)
    rows_csv('추가원본',table)
