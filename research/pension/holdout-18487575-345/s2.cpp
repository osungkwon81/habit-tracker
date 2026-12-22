#include "anchor2.hpp"
void Features::load(const History& h,int r){
    int prev=h[r-1]%100;
    for(int w=0;w<12;w++){
        int n=min(r-1,widths[w]);Matrix m{};
        for(int i=1;i<n;i++){
            int x=h[r-i]%100,y=h[r-1-i]%100;
            int a=wrap(prev%10-y%10),b=wrap(prev/10-y/10);
            double v=exp(-2.*i/n);
            m[0][x]+=!a;m[1][x]+=!b;m[2][x]+=v/(1+distance10(a,0)+distance10(b,0));
            m[3][wrap(x+prev-y,100)]+=v;
            m[4][wrap(x/10+b)*10+wrap(x%10+a)]++;
            m[5][wrap(x/10+a)*10+wrap(x%10+b)]+=v;
            m[6][wrap(x/10+b)*10+x%10]+=v;
            m[7][wrap(2*prev-x,100)]+=v/(1+distance10(a,0));
        }
        storeMatrix(m,w);
    }
}
#include "search5.hpp"
