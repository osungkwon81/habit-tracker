#include "common5.hpp"
Batch anchored(const History& h,const DataRow& d,int k,const Features& f){
    Batch a=d.a;
    if(k<8)return d.repair(h,a,k);
    Batch out=a;
    int protect=k-8;
    for(int j=0;j<4;j++){
        if(j==protect)continue;
        if(abs(j-protect)==1&&dif(out[j],out[protect])<3){
            for(int i=1;i<100;i++){
                int x=((a[j]/10000+i*37)%100)*10000+a[j]%10000;
                if(dif(x,out[protect])>=3&&find(h.begin()+1,h.begin()+d.r,x)==h.begin()+d.r){out[j]=x;break;}
            }
        }
    }
    return d.repair(h,out,3);
}
