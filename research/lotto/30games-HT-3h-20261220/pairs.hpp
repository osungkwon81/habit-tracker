#pragma once
#include "../30games-HD-2h-20261220/transfer.hpp"
struct PairHT{Record a; Hand h,t;};
bool beatsHT(const Totals& b,const Totals& a){
    if(b[2]!=a[2])return b[2]>a[2];
    if(b[0]!=a[0])return b[0]>a[0];
    return b[1]>a[1];
}
bool fits(const PairHT& z,const Hand& h){
    return verifyHD(z.a.row.a,h.g,27)&&safe(h.area,z.a.a)&&h.area[2]<=7050;
}
const Hand& parentHT(const PairHT& z,int k){
    if(k==1||beatsHT(z.t.area,z.h.area))return z.t;
    return z.h;
}
vector<PairHT> getPairs(int id){
    int count=id==0?150:id==1?900:18900;
    vector<PairHT> v(count);
    ifstream f("data/pairs"+to_string(id)+".bin",ios::binary);
    assert(f.read((char*)v.data(),sizeof(PairHT)*count)&&f.peek()==EOF);
    return v;
}
