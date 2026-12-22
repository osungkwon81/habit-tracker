#include "hybrid.hpp"
struct Stats{
    long long n=0,kept=0,common=0,reverted=0;
    long long cover[3]{},ref[3]{},slices[3]{},group[3]{},worst=ALL;U hash=1469598103934665603ULL;
    void add(const Record& a,const Output& b,int index){
        ++n;reverted+=b.reverted;
        for(int k=0;k<3;k++){
            cover[k]+=b.areas[k];ref[k]+=a.a[k];
            assert(b.areas[k]>=a.a[k]);
        }
        slices[index%150/50]+=b.areas[0]-a.a[0];
        worst=min(worst,(long long)b.areas[0]-a.a[0]);
        for(int j=0;j<30;j++){
            U x=b.g[j];int unchanged=x==a.row.a[j];
            kept+=unchanged;group[j/10]+=unchanged;
            common+=bits(x&a.row.a[j]);
            hash=(hash^x)*1099511628211ULL;
        }
    }
    void report(){
        cout<<n<<' '<<hash<<' '<<kept<<' '<<common<<' '<<reverted<<' '<<worst;
        for(auto a:cover)cout<<' '<<a;for(auto a:ref)cout<<' '<<a;
        for(auto a:slices)cout<<' '<<a;for(auto a:group)cout<<' '<<a;cout<<endl;
    }
};
int main(int argc,char** argv){
    setup();
    if(string(argv[1])=="batch"){
       int t=stoi(argv[2]),p=stoi(argv[3]),count=stoi(argv[4]);
       auto data=readCases(t,p,count);int code;string rule;
       while(cin>>code>>rule){
            auto s=parseSpec(rule);Stats m;
            for(int i=0;i<(int)data.size();i++)m.add(data[i],combine(data[i],code,s),i);
            m.report();
       }
    }else if(string(argv[1])=="publish"){
       int code=stoi(argv[2]);Spec s=parseSpec(argv[3]);string name=argv[4];
       assert(!filesystem::exists(name));ofstream out(name+".part",ios::binary);assert(out);
       for(auto [first,p,n]:vector<array<int,3>>{{805,3341,16},{955,2001,16},{1106,2101,100},{1106,3001,10}}){
            auto data=readCases(first,p,n);Stats m;int checked=0;
            for(int i=0;i<(int)data.size();i++){
                auto x=combine(data[i],code,s);m.add(data[i],x,i);
                if(i==0||(n==100&&i/150==((i%150)*43+17)%100)){assert(census(x.g)==x.areas);checked++;}
                emit(out,x.g);emit(out,x.areas);emit(out,(int)x.reverted);
            }
            cout<<first<<' '<<p<<' '<<checked<<' ';m.report();
       }
       out.close();assert(out);filesystem::rename(name+".part",name);
    }else return 1;
}
