#include "walking.hpp"
#include <tuple>
using Table=array<Batch,N>;
Table base;
vector<Draw> days(N);
void loadBase(){
    ifstream f("frozen.dat");
    for(int r=2;r<N;r++){
        int v;f>>v;assert(v==r);
        for(int& a:base[r]){f>>a;assert(f);}
    }
}
int replace(int r,int k,int id){
    int x=base[r][k],z=digit(x,1);
    int index=id-1,b=index%K,a=index/K%K,width=index/(K*K)+2;
    auto q=days[r].rank[2][z].ranks;
    return q[b].first(q[a].keep(1023,width))*100+x%100;
}
int main(int argc,char**argv){
    assert(argc==2);
    const bool learn=string(argv[1])=="fit";
    loadBase();History y=load(),past{};
    past[1]=y[1];
    for(int r=2;r<=(learn?282:345);r++){
        for(int z=0;z<10;z++)days[r].rank[2][z].make(past,r,2,z);
        past[r]=y[r];
    }
    if(learn){
        vector<pair<int,int>> positions;
        for(int r=2;r<=282;r++)for(int k=0;k<4;k++)if(y[r]%100==base[r][k]%100)positions.emplace_back(r,k);
        tuple<int,int,int,int> best={-1,-1,-1,0};
        int hist[282]={};
        for(int id=1;id<=6*K*K;id++){
            int a=0,b=0,c=0;
            for(auto [r,k]:positions)if(replace(r,k,id)==y[r]%1000){
                a++;b+=k<2;c+=base[r][k]%1000==y[r]%1000;
            }
            hist[a]++;
            best=max(best,make_tuple(a,b,c,-id));
        }
        auto [f,p,h,neg]=best;
        ofstream f1("third-locked.dat");
        f1<<-neg<<' '<<f<<' '<<p<<' '<<h<<' '<<positions.size()<<'\n';
        int diff[10]={};
        for(auto [r,k]:positions){
            int x=base[r][k];
            diff[digit(x,1)]+=(replace(r,k,-neg)==y[r]%1000)-(x%1000==y[r]%1000);
        }
        for(int v:diff)f1<<v<<' ';
        f1<<'\n';
        for(int i=0;i<=f;i++)f1<<i<<' '<<hist[i]<<'\n';
        cout<<"locked "<<-neg<<" eligible "<<positions.size()<<" hits "<<f<<" early "<<p<<" retained "<<h<<endl;
    }else{
        ifstream f("third-locked.dat");
        int id,v;f>>id;for(int j=0;j<4;j++)f>>v;
        int delta[10],pref[10]={};for(int& z:delta)f>>z;assert(f);
        ofstream out("three.dat");
        for(int r=2;r<N;r++){
            out<<r;
            for(int k=0;k<4;k++)out<<' '<<replace(r,k,id);
            for(int k=0;k<4;k++){
                int x=base[r][k];
                out<<' '<<(pref[digit(x,1)]>0?replace(r,k,id):x%1000);
            }
            out<<'\n';
            if(r<=282)for(int k=0;k<4;k++){
                int x=base[r][k];
                if(x%100==y[r]%100)pref[digit(x,1)]+=(replace(r,k,id)==y[r]%1000)-(x%1000==y[r]%1000);
            }
            if(r==282)assert(equal(pref,pref+10,delta));
        }
    }
}
