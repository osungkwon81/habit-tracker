#define INDEPENDENT_ENDINGS
#include "first.hpp"
void Features::load(const History& h,int r){
    if(r<4)return;
    for(int w=0;w<12;w++){
        Matrix m{};int n=min(widths[w],r-1);
        for(int j=1;j+1<n;j++){
            int y=h[r-j]%100,a=h[r-j-1],b=h[r-j-2],p=h[r-1],q=h[r-2];
            int pos=dif(p,a)*2+dif(q,b),move=0,near=0;
            for(int k=0;k<4;k++){
                move+=distance10(wrap(digit(a,k)-digit(b,k)),wrap(digit(p,k)-digit(q,k)));
                near+=2*distance10(digit(a,k),digit(p,k))+distance10(digit(b,k),digit(q,k));
            }
            int du=wrap(p%10-a%10),dt=wrap(digit(p,1)-digit(a,1));
            int z=wrap(y/10+dt)*10+wrap(y%10+du);
            m[0][y]+=exp(-.55*pos);m[1][y]+=exp(-.25*move);m[2][y]+=exp(-.15*near);
            m[3][z]+=exp(-.25*move);m[4][z]+=1./(1+pos+near);
            m[5][wrap(y/10+du)*10+wrap(y%10+dt)]+=exp(-.12*near);
            m[6][y]+=exp(-.25*move-.2*pos-2.*j/n);
            m[7][y]+=1./(1+distance10(p%10,a%10)+distance10(q%10,b%10));
        }
        storeMatrix(m,w);
    }
}
#include "search5.hpp"
