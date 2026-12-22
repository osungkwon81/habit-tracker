#define INDEPENDENT_ENDINGS
#include "first.hpp"
void Features::load(const History& h,int r){
    int delay[]={1,2,3,5,7,9,13,16};
    auto guess=[&](int j,int t){
        int x=h[j-delay[t]]%100,base=h[j-1]%100;
        if(t%3==0)return x;
        int y=h[j-2*delay[t]]%100;
        if(t%3==1)return wrap(2*(x/10)-y/10)*10+wrap(2*(x%10)-y%10);
        return wrap(base/10+x%10-y%10)*10+wrap(base%10+x/10-y/10);
    };
    for(int w=0;w<12;w++){
        Matrix f{};
        for(int t=0;t<8;t++){
            int lo=max(r-widths[w],2*delay[t]+1);
            if(lo>=r)continue;
            int now=guess(r,t);double diff[100]{},u[10]{},v[10]{};
            for(int j=lo;j<r;j++){
                int pred=guess(j,t),z=h[j]%100;
                int a=wrap(z%10-pred%10),b=wrap(z/10-pred/10);
                double weight=exp(-2.*(r-j)/(r-lo))*(pred%10==now%10?1.5:1.);
                diff[10*b+a]+=weight;u[a]+=weight;v[b]+=weight;
            }
            for(int z=0;z<100;z++){
                int a=wrap(z%10-now%10),b=wrap(z/10-now/10);
                f[t][z]=diff[10*b+a]+.16*(u[a]+v[b]);
            }
        }
        storeMatrix(f,w);
    }
}
#include "search5.hpp"
