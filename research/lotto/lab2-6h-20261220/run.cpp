#include "methods.hpp"
struct Report {
    long long size=0,backup=0,total[5]{};
    U signature=0x608ad48de84fb04cULL;
    void add(const Scene& z,const Response& v,ostream* save=nullptr,bool test=false){
        const auto& f=z.x;const auto& a=v.games;Pack full=bundle(f,a);
        assert(validPack(full));
        int singleArea=linearArea(a);
        int unionArea=area30(full);int upper=upperArea(full,4);
        int extra=unionArea-f.firstThird;
        assert(extra>0&&extra<=singleArea&&singleArea<=1875065);
        for(U m:a)signature=signature*0x983adb681aced38fULL^m;
        total[0]+=singleArea;total[1]+=unionArea;total[2]+=extra;total[3]+=upper;
        for(U m:a)total[4]+=hasTicket(f.second,m);
        size++;backup+=v.backup;
        if(save){
            int third=upperArea(full,5);
            if(test){
                assert(census(full)==(Totals{unionArea,upper,third}));
                assert(byEnumeration(a)==singleArea);
                assert(byEnumeration(z.base)==f.firstThird);
            }
            emit(*save,a);emit(*save,singleArea);emit(*save,unionArea);emit(*save,extra);
            emit(*save,upper);emit(*save,third);emit(*save,v.backup);
        }
    }
    void show(){cout<<size<<' '<<signature<<' '<<backup;for(auto v:total)cout<<' '<<v;cout<<endl;}
};
int main(int argc,char**argv){
    init();
    if(string(argv[1])=="screen"){
        auto frames=load(stoi(argv[2]));vector<Scene> scenes;
        for(auto& x:frames)scenes.emplace_back(x);
        int k;string text;
        while(cin>>k>>text){
            auto rule=parseSpec(text);Report stats;
            for(auto& v:scenes)stats.add(v,choose2(v,k,rule));
            stats.show();
        }
        return 0;
    }
    assert(string(argv[1])=="capture");
    int k=stoi(argv[2]);auto s=parseSpec(argv[3]);string path=argv[4];
    assert(!filesystem::exists(path));ofstream f(path+".part",ios::binary);assert(f);
    auto data=load(2);Report stats;int n=0;
    for(int i=0;i<int(data.size());i++){
        Scene z(data[i],k>=0&&k<2);auto chosen=choose2(z,k,s);
        bool test=i==0||i==17400||(i>=2400&&i<17400&&((i-2400)/150==(i%150*37+19)%100));
        if(k>=0&&k<2)for(auto m:chosen.games)assert(hasTicket(z.ordered,m));
        n+=test;
        stats.add(z,chosen,&f,test);
    }
    f.close();assert(f&&n==152);filesystem::rename(path+".part",path);cout<<n<<' ';stats.show();
}
