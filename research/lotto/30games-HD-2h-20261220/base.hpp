#pragma once
#include "../30games-hybrid-3h-20261220/hybrid.hpp"
struct Hand{Pack g;Totals area;};
struct SignalsD{
    int delta,upper,momentum,absolute;
    int byGroup[6],byNumber[45];
};
using Trend=array<SignalsD,6>;
constexpr int windowsD[]={8,16,26,50,64,100};
struct RowHD{
    Record orig;
    Hand d,h27,h29;
};
struct BatchHD{RowHD b;Trend trend;};
void readHand(ifstream& f,Hand& h,bool extra){
    assert(f.read((char*)&h.g,sizeof(Pack))&&f.read((char*)&h.area,sizeof(Totals))&&validPack(h.g));
    if(extra){int v;assert(f.read((char*)&v,sizeof(int))&&v==0);}
}
vector<BatchHD> samples(int t,int firstp,int n){
    vector<BatchHD> v;v.reserve(n*150);
    ifstream q("data/past.bin",ios::binary);
    q.seekg((t-655)*sizeof(Trend));array<Trend,150> m{};assert(q.read((char*)&m,sizeof(m)));
    for(int p=firstp;p<firstp+n;p++){
        ifstream f("data/"+to_string(p)+".sample",ios::binary);assert(f);
        for(int j=0;j<150;j++){
            BatchHD z{};assert(f.read((char*)&z.b,sizeof(RowHD)));
            auto& b=z.b.orig.row;assert(b.p==p&&b.t==t+j&&b.seed==experimentSeed(p,b.t));
            z.trend=m[j];v.push_back(z);
        }
        assert(f.peek()==EOF);
    }
    return v;
}
