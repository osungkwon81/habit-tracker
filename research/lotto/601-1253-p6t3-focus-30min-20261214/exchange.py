from deliver import *
def build_exchange():
    assert digest(OPT)==json.loads((HERE/'build.json').read_text())['files'][str(OPT.relative_to(HERE.parent))]
    body=OPT.read_text().split('int main(int argc')[0]
    assert body.count('if(upper>0) list.push_back')==1
    code='#include <cstring>\nint fixedSlots=0;\n'+body.replace('if(upper>0) list.push_back','if(i>=fixedSlots && upper>0) list.push_back')+r'''
void store(const Set& chosen,int exact,int count){
    std::cout.write((const char*)chosen.data(),80);
    std::cout.write((const char*)&exact,4);
    std::cout.write((const char*)&count,4);
}
int main(int argc,char**argv){
    tables();
    std::ios::sync_with_stdio(false);
    std::vector<Mask> pool(260);
    int n=std::stoi(argv[1]);
    for(int r=0;r<n;r++){
        std::cin.read((char*)pool.data(),2080);
        for(int k=0;k<4;k++){
            Set start;std::cin.read((char*)start.data(),80);assert(std::cin);
            for(Mask x:start)assert(std::find(pool.begin(),pool.end(),x)!=pool.end());
            for(int fixed:{0,5}){
                fixedSlots=fixed;Set cur=start;int count=0;
                bool stop=false;int exact=Layout(cur).covered;
                for(int step=1;step<=10;step++){
                    if(!stop){
                        Layout before(cur);
                        auto move=bestMove(before,pool);
                        if(!move.bound)stop=true;
                        else {
                            assert(move.bound>0 && move.slot>=fixed);
                            cur[move.slot]=pool[move.index];
                            exact+=move.bound;count++;
                            assert(exact==Layout(cur).covered);
                        }
                    }
                    if(step<=3 || step==10)store(cur,exact,count);
                    if(k==3)break;
                }
                if(k==3)break;
            }
        }
    }
    std::cout.flush();return std::cout?0:2;
}
'''
    (WORK/'exchange.cpp').write_text(code)
    subprocess.run(['clang++','-mcpu=native','-std=c++17','-O3',WORK/'exchange.cpp','-o',WORK/'exchange'],check=True)
    stamp={'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),'files':{p:digest(HERE/p) for p in ['교체대조.md','exchange.py','guard-lock.json']},'compiled':digest(WORK/'exchange'),'src':digest(WORK/'exchange.cpp')}
    with (HERE/'exchange-lock.json').open('x') as f:json.dump(stamp,f,indent=1)
key=[5,14,25,11]
def exchange(tag):
    p,a,b,_=EXT[tag]
    src=HERE/(tag+'-guard.npz')
    start=time.monotonic()
    while not src.exists() or not zipfile.is_zipfile(src):
        if time.monotonic()-start>360:raise TimeoutError(tag)
        time.sleep(2)
    original=np.load(src)
    v=original['games'][:,key]
    n=len(v);r=original['rounds']
    source=np.empty((n,300),'u8')
    for pp,_,x in grouped(p,a,b,tag):
        s=slice((pp-p)*(b-a+1),(pp-p+1)*(b-a+1))
        ix=x[:,0]['options']['blocks'][:,0]
        source[s,:260]=x[:,0]['deck'].reshape(-1,1200,10)[np.arange(len(ix))[:,None],ix].reshape(-1,260)
    source[:,260:]=v.reshape(n,40)
    out=subprocess.run([WORK/'exchange',str(n)],input=source.tobytes(),stdout=subprocess.PIPE,check=True)
    dt=np.dtype([('g','<u8',10),('fair','<i4'),('count','<i4')])
    m=np.frombuffer(out.stdout,dtype=dt).reshape(n,25)
    g=m['g'];f=m['fair']
    base=np.repeat(original['fair'][:,key],[8,8,8,1],axis=1)
    assert np.all(f>=base)
    assert np.all((m['count']==0)==(f==base))
    assert np.all(np.diff(f[:,:24].reshape(n,6,4),axis=-1)>=0)
    assert np.all(g[:,:24].reshape(n,3,2,4,10)[:,:,1,:,:5]==v[:,:3,None,:5])
    name=WORK/(tag+'.exchange')
    g.tofile(name)
    subprocess.run([WORK/'count',name,name.with_suffix('.vfy'),'6247','16'],check=True)
    assert np.array_equal(f,np.fromfile(name.with_suffix('.vfy'),'i4').reshape(n,25))
    grades=results(g,r)
    stats(g,grades,f,r)
    with np.load(HERE/(tag+'.npz')) as core:assert np.all(num(grades)<=core['sub'][:,0,0,None,:])
    kept=(g[:,:,:,None]==v[:,None,0,None,:]).any(-1).sum(-1)
    save(tag+'-exchange',games=g,grades=grades,fair=f,count=m['count'],kept=kept,rounds=r)
    print(tag,n,'changed Q',m['count'][:,-1].sum(),'time',time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    build_exchange()
    for tag in [*PRIMARY,*EXTRA,'early']:exchange(tag)
