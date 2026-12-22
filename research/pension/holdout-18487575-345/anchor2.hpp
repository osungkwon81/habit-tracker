#include "common5.hpp"
Batch promoted(const History& h,const DataRow& d,int k,const Features& f){
    const auto& a=d.a;
    int best=-10000000,low=0,high=1;
    for(int i=0;i<3;i++)for(int j=i+1;j<4;j++){
        if(a[j]%10>7)continue;
        int l=d.rank(a[i]),r=d.rank(a[j]);
        int s=18*((l<2)+(r<2))+(k%3==1?7*(l==1||r==1):k%3==2?7*(l==0||r==0):0)
              -(k/3)*5*(j-1)+min(3,dif(a[i],a[j]));
        if(s>best){best=s;low=i;high=j;}
    }
    Batch b={a[low],a[high],0,0};
    int pos=2;
    for(int j=high+1;j<4;j++)b[pos++]=a[j];
    for(int u=9;pos<4&&u>a[high]%10;u--)if(d.rank(u)==4){b[pos]=d.p[pos]/10*10+u;pos++;}
    assert(pos==4);
    if(b[2]%10>b[3]%10)swap(b[2],b[3]);
    const int repair[]={0,4,1,2,7,3,6,1,0,5,4,7};
    return d.repair(h,b,repair[k]);
}
Batch anchored(const History& h,const DataRow& d,int k,const Features& f){return promoted(h,d,k,f);}
