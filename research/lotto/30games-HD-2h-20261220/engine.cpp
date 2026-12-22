#include "transfer.hpp"
struct SummaryHD{
    long long n=0,retry=0,backup=0,range[3]{},ref[3]{},fromD=0,sameD=0,sharedNums=0;
    U hash=0x1636276b359a41d9ULL;
    void add(const RowHD& x,const Finished& f,int k){
        auto& g=f.h.g;
        assert(safe(f.h.area,x.orig.a)&&verifyHD(x.orig.row.a,g,k));
        n++;retry+=f.fallback>0;backup+=f.fallback>=3;
        for(int j=0;j<3;j++)range[j]+=f.h.area[j],ref[j]+=x.orig.a[j];
        for(int i=0;i<30;i++)if(g[i]!=x.orig.row.a[i]){
            hash=hash*0xc6a4a7935bd1e995ULL^(g[i]+i);int mx=0;
            for(auto d:x.d.g)mx=max(mx,bits(g[i]&d));
            sameD+=mx==6;fromD+=mx;sharedNums+=bits(g[i]&x.orig.row.a[i]);
        }
    }
    void print(){
        cout<<n<<' '<<hash<<' '<<retry<<' '<<backup;
        for(auto a:range)cout<<' '<<a;
        for(auto a:ref)cout<<' '<<a;
        cout<<' '<<fromD<<' '<<sameD<<' '<<sharedNums<<endl;
    }
};
int main(int argc,char**argv){
    setup();
    if(string(argv[1])=="select"){
        auto v=samples(stoi(argv[2]),stoi(argv[3]),stoi(argv[4]));int k;string rule;
        while(cin>>k>>rule){
            auto s=parseSpec(rule);SummaryHD m;
            for(const auto& z:v)m.add(z.b,buildHD(z,k,s,false),k);
            m.print();
        }
        return 0;
    }
    assert(string(argv[1])=="capture");
    int k=stoi(argv[2]);auto spec=parseSpec(argv[3]);string name=argv[4];bool staticOnly=stoi(argv[5])!=0;
    assert(!filesystem::exists(name));ofstream dest(name+".part",ios::binary);assert(dest);
    for(auto [t,p,n]:vector<array<int,3>>{{955,2001,16},{1106,2101,100},{1106,3001,10}}){
        auto v=samples(t,p,n);SummaryHD m;int check=0;
        for(int i=0;i<(int)v.size();i++){
            auto& z=v[i];auto h=buildHD(z,k,spec,staticOnly);m.add(z.b,h,k);
            if(i==0||(n==100&&i/150==(i%150*37+43)%100)){
                assert(census(h.h.g)==h.h.area);++check;
            }
            emit(dest,h.h.g);emit(dest,h.h.area);emit(dest,h.fallback);emit(dest,h.speed);
        }
        cout<<t<<' '<<p<<' '<<check<<' ';m.print();
    }
    dest.close();assert(dest);filesystem::rename(name+".part",name);
}
