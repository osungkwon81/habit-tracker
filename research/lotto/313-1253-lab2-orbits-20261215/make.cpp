#include <array>
#include <algorithm>
#include <vector>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <fstream>
#include <iostream>
#include <chrono>
#include <thread>
#include <mutex>
#include <set>
using namespace std;
using M=uint64_t;
constexpr M full=(1ULL<<45)-1;
M rot(M x,int k){return ((x>>k)|(x<<(45-k)))&full;}
M next6(M x){M a=(x&-x),z=x+a;return z|(((x^z)>>2)/a);}
struct Rng {
    M s;
    M next(){M z=(s+=0x9E3779B97F4A7C15ULL);z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}
    int roll(int n){M r;do{r=next();}while(r<(-M(n))%n);return r%n;}
};
int C[46][7],sz[46],period[1400000],idx[1400000],offset[7],featureCount=0;
inline int bits(M x){return __builtin_popcountll(x);}
inline int low(M x){return __builtin_ctzll(x);}
inline int indexOf(M x){int k=0,v=0;while(x){v+=C[low(x)][++k];x&=x-1;}return v+offset[k];}
struct Feature{M base;array<int,56> f;};
vector<Feature> all;
vector<Feature> mini;
void setup(){
    for(int n=0;n<=45;n++){
        C[n][0]=1;
        if(n)for(int k=1;k<=6;k++)C[n][k]=C[n-1][k]+C[n-1][k-1];
    }
    for(int k=2;k<=5;k++){
        offset[k]=offset[k-1]+C[45][k-1];
        for(M x=(M(1)<<k)-1;x<=full;x=next6(x)){
            int key=indexOf(x);assert(key<1400000);
            if(idx[key])continue;
            int j=++featureCount;
            for(int i=0;i<45;i++)idx[indexOf(rot(x,i))]=j;
            period[j]=45;
            for(int i=1;i<=45;i++)if(rot(x,i)==x){period[j]=i;break;}
        }
    }
    for(M x=63;x<=full;x=next6(x)){
        if(!(x&1))continue;
        bool first=true;
        for(M v=x&(x-1);v;v&=v-1)if(rot(x,low(v))<x){first=false;break;}
        if(!first)continue;
        int len=45;for(int i:{15,45})if(rot(x,i)==x){len=i;break;}
        Feature f{};f.base=x;
        int pt[7]={0,0,0,15,35,50,56};
        for(M s=(x-1)&x;s;s=(s-1)&x){
            int k=bits(s);if(k>1)f.f[pt[k]++]=idx[indexOf(s)];
        }
        assert(pt[5]==56);
        if(len==15)mini.push_back(f);else all.push_back(f);
    }
    assert(45*all.size()+15*mini.size()==8145060&&mini.size()==7);
    cout<<"features "<<featureCount<<" "<<all.size()<<" "<<mini.size()<<endl;
}
long long both(int t,int j){
    long long sum=0;
    for(int a=0;a<=j;a++)for(int b=0;b<=6-j;b++)for(int c=0;c<=6-j;c++){
        int d=6-a-b-c;
        if(d>=0&&a+b>=t&&a+c>=t)sum+=(long long)C[j][a]*C[6-j][b]*C[6-j][c]*C[33+j][d];
    }
    return sum;
}
array<double,6> weights(int mode){
    array<double,6>w{};
    if(mode==1)w[2]=1;
    if(mode==2)w[3]=1;
    if(mode==7)w[4]=1;
    for(int t=3;t<=5;t++)if(mode==t||mode==6)for(int k=2;k<=5;k++){
        for(int j=0;j<=k;j++)w[k]+=((k-j)%2?-1.:1.)*C[k][j]*both(t,j)/both(t,6);
    }
    return w;
}
mutex printGuard;
void searchPool(int mode,long deadline){
    Rng r{0x52494e4731323030ULL+M(mode)};
    vector<double> count(featureCount+1);
    auto coeff=weights(mode);
    array<double,56> w{};for(int i=0;i<56;i++)w[i]=coeff[i<15?2:i<35?3:i<50?4:5];
    auto update=[&](const Feature& g,int len,int sign){
        double d=0;
        for(int i=0;i<56;i++)if(w[i]){
            int a=g.f[i];double dx=sign*double(len)/period[a];
            d+=sign*w[i]*(count[a]+dx*.5);
            count[a]+=dx;
        }
        return d;
    };
    int j1=r.roll(7),j2;do{j2=r.roll(7);}while(j2==j1);
    update(mini[j1],15,1);update(mini[j2],15,1);
    vector<char>used(all.size());array<int,266> sel{};
    double score=0;for(int& j:sel){do{j=r.roll(all.size());}while(used[j]);used[j]=1;score+=update(all[j],45,1);}
    ofstream log("loss-"+to_string(mode)+".tsv");
    log<<setprecision(16)<<"steps\taccepted\tscore\n";
    long n=0,accepted=0;double initial=score;
    auto save=[&](){
        ofstream f("R"+to_string(mode)+".tsv");
        f<<mini[j1].base<<"\t15\n"<<mini[j2].base<<"\t15\n";
        for(int j:sel)f<<all[j].base<<"\t45\n";
        f.close();assert(f);
    };
    log<<n<<'\t'<<accepted<<'\t'<<score<<endl;
    while(mode&&time(nullptr)<deadline){
        for(int i=0;i<8192;i++){
            int slot=r.roll(266),prev=sel[slot],trial;
            do{trial=r.roll(all.size());}while(used[trial]);
            double delta=update(all[prev],45,-1)+update(all[trial],45,1);
            if(delta<=1.e-9){
                used[prev]=0;used[trial]=1;sel[slot]=trial;
                score+=delta;accepted++;
            }else{
                update(all[trial],45,-1);update(all[prev],45,1);
            }
            n++;
        }
        if(!(n%4194304))log<<n<<'\t'<<accepted<<'\t'<<score<<endl;
    }
    log<<n<<'\t'<<accepted<<'\t'<<score<<endl;
    save();lock_guard<mutex> guard(printGuard);
    cout<<time(nullptr)<<" R"<<mode<<" steps "<<n<<" accept "<<accepted<<" loss "<<initial<<" -> "<<score<<endl;
}
int main(int argc,char**argv){
    assert(argc==2);long start=stol(argv[1]);setup();
    for(int t=3;t<=5;t++)cout<<"level "<<t<<" count "<<both(t,6)<<endl;
    while(time(nullptr)<start)this_thread::sleep_for(chrono::milliseconds(150));
    cout<<"started "<<time(nullptr)<<endl;
    searchPool(0,start);
    for(int batch=0;batch<2;batch++){
        vector<thread> active;
        for(int id:batch?vector<int>{2,6,7}:vector<int>{1,3,4,5})active.emplace_back(searchPool,id,start+300*(batch+1));
        for(auto& v:active)v.join();
    }
    cout<<"ready "<<time(nullptr)<<endl;
}
