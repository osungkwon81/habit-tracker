#define anchored originalPromotion
#include "anchor2.hpp"
#undef anchored
Batch anchored(const History& h,const DataRow& d,int k,const Features& f){
    Batch keep=d.repair(h,d.a,k%8);
    Batch swap=promoted(h,d,k,f);
    if(k==0)return keep;
    if(k==1)return swap;
    int changes=0,votes=0;
    for(int slot=0;slot<2;slot++)if(keep[slot]%10!=swap[slot]%10)changes++;
    if(!changes)return k%2?swap:keep;
    for(int window:{1,3,5,7,9,11}){
        int gap=0;
        for(int i=0;i<2;i++)gap+=f.bank[window*8+k%8][swap[i]%100]-f.bank[window*8+k%8][keep[i]%100];
        votes+=(k%2?-1:1)*gap>0;
    }
    return votes>=2+k%4?swap:keep;
}
