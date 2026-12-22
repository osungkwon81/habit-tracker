#define anchored originalPromotion
#include "anchor2.hpp"
#undef anchored
Batch anchored(const History& h,const DataRow& d,int k,const Features& f){
    Batch keep=d.repair(h,d.a,k%8);
    Batch next=promoted(h,d,k,f);
    int missing=0,pref=0;
    for(int x:next)missing+=d.rank(x)>3;
    for(int i=0;i<2;i++)pref+=int(d.rank(next[i])<2)-int(d.rank(keep[i])<2);
    if(missing>1||pref<1)return keep;
    return next;
}
