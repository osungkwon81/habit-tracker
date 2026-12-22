#include "models.hpp"
#include <ctime>
constexpr int N=11*64+1;
using Packet=array<M,N*10>;
struct Count{
    M carry[16]{};
    void step(M x){
        for(int b=0;x;b++){M v=x&carry[b];carry[b]^=x;x=v;}
    }
    int count(int t)const{
        int v=0;for(int j=0;j<16;j++)v+=((carry[j]>>t)&1)<<j;
        return v;
    }
};
struct Run{
    Count hits[N],high[N];
    void apply(const Packet* d,int panels,Rng& rng,bool audit){
        M ball[45]{},draw[64]{};
        for(int i=0;i<64;i++){
            while(bits(draw[i])<6)draw[i]|=M(1)<<rng.roll(45);
            for(M x=draw[i];x;x&=x-1)ball[low(x)]|=M(1)<<i;
        }
        for(int p=0;p<panels;p++){
            const M* line=d[p].data();
            for(int k=0;k<N;k++){
                M one=0;
                for(int j=0;j<10;j++){
                    M v=*line++,m=v;
                    M a=ball[low(v)];v&=v-1;
                    M b=ball[low(v)];v&=v-1;
                    M c=ball[low(v)];v&=v-1;
                    M x=ball[low(v)];v&=v-1;
                    M y=ball[low(v)];v&=v-1;
                    M z=ball[low(v)];
                    M l1=a|b|c,l2=(a&b)|((a|b)&c),l3=a&b&c;
                    M r1=x|y|z,r2=(x&y)|((x|y)&z),r3=x&y&z;
                    M h=l3|r3|(l1&r2)|(l2&r1);
                    M u=(l3&r1)|(l1&r3)|(l2&r2);
                    if(audit&&p==0)for(int i=0;i<64;i++){
                        int n=bits(draw[i]&m);
                        assert(((h>>i)&1)==(n>=3)&&((u>>i)&1)==(n>=4));
                    }
                    one|=h;
                    if(u)high[k].step(u);
                }
                hits[k].step(one);
            }
        }
    }
};
int main(int argc,char**argv){
    string work=argv[1];int last=stoi(argv[2]);
    int panels=last-12;long end=stol(argv[3]);
    loadModel(work);initBank(work);
    auto allrows=make_unique<Packet[]>(panels*253);
    auto banks=make_unique<Suite>();auto chosen=make_unique<Portfolio>();
    for(int p=13;p<=last;p++)for(int a=1001;a<=1253;a+=50){
        int b=min(a+49,1253);
        string key=to_string(p)+"-"+to_string(a)+"-"+to_string(b);
        ifstream raw(work+"/../raw-"+key+".dat",ios::binary),ix(work+"/select-"+key+".part",ios::binary);
        Input src;
        for(int t=a;t<=b;t++){
            assert(raw.read((char*)&src,108452)&&ix.read((char*)chosen.get(),sizeof(Portfolio)));
            assert(src.round==t&&src.panel==p);
            populate(*banks,src);
            auto& pack=allrows[(t-1001)*panels+p-13];int n=0;
            for(int g=0;g<groups;g++)for(int k=4;k<68;k++)for(auto id:(*chosen)[g][k])pack[n++]=(*banks)[g][id];
            for(auto id:src.end)pack[n++]=src.pool[id];
            assert(n==N*10);
        }
    }
    int trials=0;long lastTime=time(nullptr);Rng rng{0x434f4e445f373438ULL};
    ofstream f("chance.csv");f<<"trial,base,high,delta,delta4,score\n";
    cout<<lastTime<<" started "<<panels<<endl;
    while(time(nullptr)<end){
        auto q=make_unique<Run>();
        for(int t=0;t<253;t++)q->apply(allrows.get()+t*panels,panels,rng,!trials&&t<2);
        for(int i=0;i<64;i++){
            int base=q->hits[N-1].count(i),high=q->high[N-1].count(i);
            int mx=-100000,my=-100000;
            double best=-1e9;
            for(int k=0;k<N-1;k++){
                int x=q->hits[k].count(i)-base,y=q->high[k].count(i)-high;
                mx=max(mx,x);my=max(my,y);
                best=max(best,x/sqrt(.23*.77)+y/sqrt(.01394));
            }
            f<<trials++<<','<<base<<','<<high<<','<<mx<<','<<my<<','<<setprecision(15)<<best<<'\n';
        }
        f.flush();
        if(time(nullptr)-lastTime>=60){lastTime=time(nullptr);cout<<lastTime<<" "<<trials<<endl;}
    }
    f.close();assert(f);cout<<time(nullptr)<<" complete "<<trials<<endl;
}
