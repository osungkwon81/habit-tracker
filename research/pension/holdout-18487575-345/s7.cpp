#define INDEPENDENT_ENDINGS
#include "anchor7.hpp"
void Features::load(const History& h,int r){
    for(int w=0;w<12;w++){
        Matrix m{};
        int n=min(r-1,widths[w]);
        for(int y=0;y<100;y++){
            int u=y%10,t=y/10;
            for(int j=1;j<=n;j++){
                int z=h[r-j]%100;
                double decay=exp(-3.*j/n);
                int a=distance10(u,z%10),b=distance10(t,z/10);
                m[0][y]+=1./(1+a*a+b*b);
                m[1][y]+=(a==0?2:1)*decay/(1+b*b);
                m[2][y]+=(b==0?2:1)*decay/(1+a*a);
                m[3][y]+=exp(-.75*(a+b))*decay;
                m[4][y]+=exp(-distance10(wrap(t-u),wrap(z/10-z%10)));
                m[5][y]+=1./(1+abs(y-z));
                m[6][y]+=a==b?decay:0.;
                m[7][y]+=(a+b<=1?1.:0.)*(j<=n/3?2:-1);
            }
        }
        storeMatrix(m,w);
    }
}
#include "search5.hpp"
