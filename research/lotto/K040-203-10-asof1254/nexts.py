from bridge import *
def make(app):
    tag='ref' if app=='baseline' else app
    path=f'work/{tag}/2101.bin'
    dest=loc(s,path)
    if not dest.exists():
        raw=run(s,app,dest.parent,where=x,stdout=subprocess.PIPE if app=='united' else subprocess.DEVNULL).stdout
        if app=='united':
            assert len(raw)==151*96000
            assert hashlib.sha256(raw[:-96000]).hexdigest()==read(s/'work/united/2101.json')['source']
            y=np.frombuffer(raw[-96000:],'u8')
            assert len(np.unique(y))==12000 and np.all(np.bitwise_count(y)==6) and np.all(y<(1<<45))
            loc(s,'latest.bin').write_bytes(raw[-96000:])
            println('verified source 150, extra 12000 unique')
    confirm(s,path)
if __name__=='__main__':
    jobs='forge wheel repair steps baseline crest united'.split()
    batch([(s,k0) for k0 in jobs])
    with ThreadPoolExecutor(3) as worker:
        fs=[worker.submit(make,m) for m in jobs[:5]]
        fs[0].result()
        crest=worker.submit(make,'crest')
        for a0 in fs[1:]+[crest]:a0.result()
    make('united')
