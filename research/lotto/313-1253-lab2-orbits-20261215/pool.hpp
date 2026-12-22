#include "base.hpp"
#include <unordered_set>
#include <sstream>
#include <string>
#include <numeric>
using V=vector<M>;
V getpool(string name,string tmp){
    V v;
    if(name=="U"){
        Rng r{0x554e49464f524d37ULL};
        unordered_set<M> seen;
        while(v.size()<12000){
            M x=0;while(bits(x)<6)x|=M(1)<<r.roll(45);
            if(seen.insert(x).second)v.push_back(x);
        }
    }else if(name=="C"){
        ifstream f(tmp+"/../raw-13-1001-1050.dat",ios::binary);
        int k,p;M seed;
        f.read((char*)&k,4);f.read((char*)&p,4);f.read((char*)&seed,8);
        assert(k==1001&&p==13);
        v.resize(12000);
        f.read((char*)v.data(),8*12000);assert(f);
    }else{
        ifstream f(name+".tsv");M x;int n;
        while(f>>x>>n){
            assert(n==15||n==45);
            for(int i=0;i<n;i++)v.push_back(rot(x,i));
        }
    }
    assert(v.size()==12000&&set<M>(v.begin(),v.end()).size()==12000);
    array<int,45> use{};
    for(M x:v){
        assert(bits(x)==6&&x<=full);
        for(;x;x&=x-1)++use[low(x)];
    }
    if(name[0]=='R')for(int a:use)assert(a==1600);
    return v;
}
template<class Fn>inline void visit(M x,Fn func){
    for(M u=x;u;u&=u-1){
        int a=C[low(u)][1];func(1,a);
        for(M v=u&(u-1);v;v&=v-1){
            int b=a+C[low(v)][2];func(2,b);
            for(M y=v&(v-1);y;y&=y-1){
                int c=b+C[low(y)][3];func(3,c);
                for(M z=y&(y-1);z;z&=z-1){
                    int d=c+C[low(z)][4];func(4,d);
                    for(M r=z&(z-1);r;r&=r-1){
                        int e=d+C[low(r)][5];func(5,e);
                        for(M t=r&(r-1);t;t&=t-1)func(6,e+C[low(t)][6]);
                    }
                }
            }
        }
    }
}
