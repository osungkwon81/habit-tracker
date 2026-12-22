#define INDEPENDENT_ENDINGS
#include "anchor2.hpp"
void Features::load(const History& h,int r){
    int lag[]={1,2,3,4,5,7,8,13,16,26,32,52};
    auto candidate=[&](int j,int delay,int mode){
        int x=h[j-delay]%100,y=h[j-delay*2]%100,p=h[j-1]%100;
        int a=x/10,b=x%10,c=y/10,d=y%10;
        switch(mode){
            case 0:return x;
            case 1:return 10*b+a;
            case 2:return wrap(2*a-c)*10+wrap(2*b-d);
            case 3:return wrap(a+p/10-c)*10+wrap(b+p%10-d);
            case 4:return wrap(a+p%10-d)*10+wrap(b+p/10-c);
            case 5:return wrap(99-x,100);
            case 6:return wrap(x+p-y,100);
            default:return wrap(p/10+b-d)*10+wrap(p%10+a-c);
        }
    };
    for(int w=0;w<12;w++){
        Matrix f{};
        for(int k=0;k<8;k++){
            double ss[10]{},tt[10]{};
            for(int offset:lag){
                if(2*offset>=r)continue;
                int from=max(2*offset+1,r-widths[w]);
                double unit=0,tens=0,both=0,n=0;
                for(int j=from;j<r;j++){
                    int guess=candidate(j,offset,k),truth=h[j]%100;
                    double weight=exp(-2.*(r-j)/widths[w]);
                    unit+=weight*(guess%10==truth%10);tens+=weight*(guess/10==truth/10);
                    both+=weight*(guess==truth);n+=weight;
                }
                int proposed=candidate(r,offset,k);
                ss[proposed%10]+=(unit+.8)/(n+8);tt[proposed/10]+=(tens+.8)/(n+8);
                f[k][proposed]+=4*(both+.08)/(n+8);
            }
            for(int y=0;y<100;y++)f[k][y]+=ss[y%10]+tt[y/10];
        }
        storeMatrix(f,w);
    }
}
#include "search5.hpp"
