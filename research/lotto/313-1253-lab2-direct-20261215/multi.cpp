#define INSPECT
#include "tourney.cpp"
#include <ctime>
constexpr int P=24,T=253,methods=K+1;
struct Slate{
    std::vector<Mask> pool;
    Picks line[methods];
    void load(Input& in,Output& sel){
        int used[L];std::fill_n(used,L,-1);
        for(int i=0;i<methods;i++)for(int k=0;k<10;k++){
            int j=sel.line[i][k];
            if(used[j]<0){used[j]=pool.size();pool.push_back(in.game[j]);}
            line[i][k]=used[j];
        }
    }
};
struct Counter{
    Mask digit[16]{};
    void inc(Mask item){
        for(int b=0;item;b++){
            Mask carry=digit[b]&item;digit[b]^=item;item=carry;
        }
    }
    int get(int k)const{
        int count=0;for(int b=0;b<16;b++)count+=((digit[b]>>k)&1)<<b;
        return count;
    }
};
struct Sim{
    Counter wins[methods],upper[methods];
    Mask h[L],u[L];
    void evaluate(const Slate* slates,RNG& rng,bool audit){
        Mask draws[64]{},ball[45]{};
        for(int i=0;i<64;i++){
            while(bits(draws[i])<6)draws[i]|=Mask(1)<<rng.roll(45);
            for(Mask x=draws[i];x;x&=x-1)ball[low(x)]|=Mask(1)<<i;
        }
        for(int p=0;p<P;p++){
            const Slate& s=slates[p];int j=0;
            for(Mask g:s.pool){
                Mask a=0,b=0,c=0,d=0;
                for(Mask x=g;x;x&=x-1){
                    Mask z=ball[low(x)];d|=c&z;c|=b&z;b|=a&z;a|=z;
                }
                h[j]=c;u[j]=d;j++;
                if(audit&&p==0)for(int i=0;i<64;i++){
                    int n=bits(g&draws[i]);
                    assert(((c>>i)&1)==(n>=3)&&((d>>i)&1)==(n>=4));
                }
            }
            for(int i=0;i<methods;i++){
                Mask reached=0,high=0;
                for(auto ix:s.line[i]){reached|=h[ix];high|=u[ix];}
                wins[i].inc(reached);
                if(high)for(auto ix:s.line[i])upper[i].inc(u[ix]);
            }
        }
    }
    void record(std::ofstream& out,int n){
        for(int i=0;i<64;i++){
            int bh=0,bu=0;double score=-1e6;
            int base=wins[K].get(i),base4=upper[K].get(i);
            for(int k=0;k<K;k++){
                int x=wins[k].get(i),y=upper[k].get(i);
                bh=std::max(bh,x);bu=std::max(bu,y);
                score=std::max(score,(x-base)/sqrt(.23*.77)+(y-base4)/sqrt(.01394));
            }
            out<<n+i<<','<<base<<','<<base4<<','<<bh<<','<<bu<<','<<std::setprecision(15)<<score<<'\n';
        }
        out.flush();
    }
};
int main(int argc,char**argv){
    assert(argc==3);
    auto cases=std::make_unique<Slate[]>(P*T);
    auto folder=std::string(argv[1])+"/";long end=std::stol(argv[2]);
    for(int p=13;p<=36;p++)for(int a=1001;a<=1253;a+=50){
        int b=std::min(1253,a+49);
        auto file=std::to_string(p)+"-"+std::to_string(a)+"-"+std::to_string(b)+".dat";
        std::ifstream raw(folder+"raw-"+file,std::ios::binary),select(folder+"ix-"+file,std::ios::binary);
        Input in;Output sel;
        for(int r=a;r<=b;r++){
            assert(raw.read((char*)&in,inputSize)&&select.read((char*)&sel,sizeof(sel)));
            assert(in.round==r&&in.panel==p);
            cases[(r-1001)*P+p-13].load(in,sel);
        }
    }
    std::ofstream unique("distinct.csv");unique<<"round,all,app\n";
    for(int t=0;t<T;t++){
        std::vector<Mask> all,base;
        for(int p=0;p<P;p++){
            auto& s=cases[t*P+p];
            for(int i=0;i<K;i++)for(int id:s.line[i])all.push_back(s.pool[id]);
            for(int id:s.line[K])base.push_back(s.pool[id]);
        }
        auto count=[](std::vector<Mask>& x){std::sort(x.begin(),x.end());return std::unique(x.begin(),x.end())-x.begin();};
        unique<<1001+t<<','<<count(all)<<','<<count(base)<<'\n';
    }
    unique.close();assert(unique);
    std::ofstream out("null.csv");out<<"trial,app,app4,best,best4,combined\n";
    RNG rng{0x4D554C5449523135ULL};long checkpoint=std::time(nullptr);
    int done=0;std::cout<<checkpoint<<" start"<<std::endl;
    while(std::time(nullptr)<end){
        auto run=std::make_unique<Sim>();
        for(int i=0;i<T;i++)run->evaluate(cases.get()+i*P,rng,!done&&i<2);
        run->record(out,done);done+=64;
        if(std::time(nullptr)-checkpoint>=30){checkpoint=std::time(nullptr);std::cout<<checkpoint<<" "<<done<<std::endl;}
    }
    out.close();assert(out);std::cout<<std::time(nullptr)<<" complete "<<done<<std::endl;
}
