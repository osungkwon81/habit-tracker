from deliver import *
def start():
    assert digest(OPT)==json.loads((HERE/'build.json').read_text())['files'][str(OPT.relative_to(HERE.parent))]
    cpp='#include <numeric>\n#include <cmath>\n#define main old_program\n#include "' +str(OPT)+'"\n#undef main\n'+verified('variance.cpp').read_text().split('int main(int argc')[0]+r'''
int main(int argc,char**argv){
    assert(argc==7);
    tables();
    for(int j=1;j<=5;j++)counts[j].resize(choose[45][j]);
    std::ifstream f(argv[1],std::ios::binary),draws(argv[2]);
    std::ofstream out(argv[3],std::ios::binary);
    int a=std::stoi(argv[4]),b=std::stoi(argv[5]),nr=std::stoi(argv[6]);
    int x=0,no;
    double mu=12000.*one/D;
    for(int r=1;r<=b;r++){
        draws>>x;assert(draws && x==r);
        Mask win=0;
        for(int k=0;k<6;k++){draws>>no;win|=Mask(1)<<(no-1);}
        draws>>no;
        Mask bonus=Mask(1)<<(no-1);
        assert(draws && bits(win)==6 && !(bonus&win));
        if(r<a)continue;
        for(int t=0;t<nr;t++){
            Deck deck;
            double value;
            f.read((char*)deck.data(),sizeof(deck));f.read((char*)&value,8);assert(f);
            uint16_t grades[5]={};
            for(Mask m:deck){
                assert(bits(m)==6 && !(m>>45));
                int h=bits(m&win);
                if(h<3)continue;
                grades[h==6?4:h==5?(m&bonus?3:2):h-3]++;
            }
            auto hist=solve(deck);
            if(r==a && t==nr-1){
                Histogram check{};
                for(int j=0;j<rawN;j++)for(int k=0;k<j;k++)++check[bits(deck[j]&deck[k])];
                assert(check==hist);
            }
            int64_t total=0;
            for(int k=0;k<=5;k++)total+=hist[k]*pairs[k];
            double v=mu+2.*total/D-mu*mu;
            assert(v>0 && std::abs(value-v)<1.e-7);
            out.write((char*)grades,10);out.write((char*)&v,8);
            if(nr==6)f.seekg(1320,std::ios::cur);
        }
        if(nr==3)f.seekg(708,std::ios::cur);
    }
    assert(f && f.peek()==EOF);out.close();assert(out);
}
'''
    code=WORK/'cross.cpp'
    code.write_text(cpp)
    subprocess.run(['clang++','-O3','-mcpu=native','-std=c++17',code,'-o',WORK/'cross'],check=True)
    dt=np.dtype([('grades','<u2',5),('v','<f8')])
    checks=[]
    start=time.monotonic()
    for nr,ext,sfx,proof in [(6,'.raw','','-inputs'),(3,'.grd','-guard','-guard-proofs')]:
        for tag in ['learn',*PRIMARY,*EXTRA,'early']:
            p,a,b,_=EXT[tag]
            name=HERE/(tag+sfx+'.npz')
            while not name.exists() or not zipfile.is_zipfile(name):
                if time.monotonic()-start>700:raise TimeoutError(tag)
                time.sleep(1)
            z=np.load(name)
            expected=json.loads((HERE/(tag+proof+'.json')).read_text())
            agg=[]
            for pp in range(p,p+4):
                src=WORK/(f'{tag}-{pp}'+ext)
                with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected[str(pp)]
                dest=src.with_suffix(ext+'.checks')
                subprocess.run([WORK/'cross',src,WORK/'draws.tsv',dest,str(a),str(b),str(nr)],check=True)
                sample=np.fromfile(dest,dt).reshape(b-a+1,nr)
                agg.append(sample)
            vals=np.concatenate(agg)
            assert np.array_equal(vals['grades'],z['raw'])
            error=float(np.abs(vals['v']-z['var']).max())
            assert error<1e-7
            checks.append([tag+sfx,vals.size,error])
            print(tag+sfx,vals.size,error,round(time.monotonic()-start,1),time.strftime('%H:%M:%S'),flush=True)
    assert sum(t[1] for t in checks)==10816*9
    with (HERE/'variance-audit.json').open('x') as f:json.dump(checks,f,indent=1)
if __name__=='__main__':start()
