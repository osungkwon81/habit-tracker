#include "fusion.hpp"
struct TotalsHT{
    long long rows=0,chosen=0,hKeep=0,tKeep=0,full=0;
    long long total[3]{};
    U signature=0x2051a94c2300bc77ULL;
    void add(const PairHT& z,const OutcomeHT& y,int k){
        auto& b=y.hand;
        assert(fits(z,b)&&b.area[2]>=parentHT(z,k).area[2]);
        int h=0,t=0;
        for(int i=0;i<30;i++)if(z.a.row.a[i]!=b.g[i]){
            U m=b.g[i];
            h+=find(z.h.g.begin(),z.h.g.end(),m)!=z.h.g.end();
            t+=find(z.t.g.begin(),z.t.g.end(),m)!=z.t.g.end();
            signature=signature*0xf3768234c993ba91ULL^(m+i);
        }
        if(k==1)assert(t>0);
        if(k==2&&y.path)assert(t>0&&h>0);
        rows++;chosen+=y.path;hKeep+=h;tKeep+=t;
        full+=b.area[2]==7050;
        for(int i=0;i<3;i++)total[i]+=b.area[i];
    }
    void print(){
        cout<<rows<<' '<<signature<<' '<<chosen<<' '<<hKeep<<' '<<tKeep<<' '<<full;
        for(auto v:total)cout<<' '<<v;
        cout<<endl;
    }
};
int main(int argc,char** argv){
    setup();
    if(string(argv[1])=="search"){
        auto v=getPairs(stoi(argv[2]));int k;string conf;
        while(cin>>k>>conf){
            auto s=parseSpec(conf);TotalsHT stats;
            for(auto& x:v)stats.add(x,Fusion(x,k,s).run(),k);
            stats.print();
        }
        return 0;
    }
    assert(string(argv[1])=="save");
    int k=stoi(argv[2]);Spec spec=parseSpec(argv[3]);string file=argv[4];
    assert(!filesystem::exists(file));ofstream out(file+".part",ios::binary);assert(out);
    TotalsHT stats;int checks=0;
    auto v=getPairs(2);
    for(int i=0;i<(int)v.size();i++){
        auto& x=v[i];auto y=Fusion(x,k,spec).run();
        stats.add(x,y,k);
        if(i==0||i==17400||(i>=2400&&i<17400&&((i-2400)/150==(i%150*41+7)%100))){
            assert(census(y.hand.g)==y.hand.area);checks++;
        }
        emit(out,y.hand.g);emit(out,y.hand.area);emit(out,y.path);
    }
    out.close();assert(out&&checks==152);filesystem::rename(file+".part",file);
    cout<<checks<<' ';stats.print();
}
