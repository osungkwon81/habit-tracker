#define INDEPENDENT_ENDINGS
#define CONSENSUS
#include "anchor9.hpp"
void Features::load(const History& h,int r){
    if(r<4)return;
    for(int w=0;w<12;w++){
        Matrix m{};int n=min(widths[w],r-1);int cur=h[r-1]%100;
        int freq[10]{},local[10]{};
        for(int i=1;i<=n;i++){
            int x=h[r-i]%100;
            freq[x/10]++;if(i<=n/2)local[x/10]++;
            double decay=exp(-2.*i/n);
            m[0][x]+=decay;
            if(i+1>n)continue;
            int prev=h[r-1-i]%100;
            int u=wrap(cur%10-prev%10),t=wrap(cur/10-prev/10);
            m[1][wrap(x/10+t)*10+wrap(x%10+u)]+=decay;
            m[2][x]+=1./(1+distance10(cur%10,prev%10)+distance10(cur/10,prev/10));
            if(i+2>n)continue;
            int older=h[r-2-i]%100;
            int a=wrap(x/10-2*(prev/10)+older/10),b=wrap(x%10-2*(prev%10)+older%10);
            int pred=wrap(2*(cur/10)-digit(h[r-2],1)+a)*10+wrap(2*(cur%10)-h[r-2]%10+b);
            m[3][pred]+=decay;
            m[4][x]+=exp(-.30*(2*dif(h[r-1],h[r-i-1])+dif(h[r-2],h[r-i-2])));
            m[5][wrap(x+cur-prev,100)]++;
        }
        for(int y=0;y<100;y++)m[6][y]=min(freq[y/10]-local[y/10],local[y/10]);
        for(int u=0;u<10;u++){
            for(int j=0;j<7;j++){
                int leader=-1;double high=0;
                for(int t=0;t<10;t++){
                    int y=t*10+u;
                    if(m[j][y]>high){high=m[j][y];leader=y;}
                    else if(m[j][y]==high)leader=-1;
                }
                if(leader>=0)m[7][leader]++;
            }
        }
        for(auto& x:m[7])if(x<2)x=0;
        storeMatrix(m,w);
        if(w==0){
            for(int y=0;y<100;y++)bank[7][y]=m[7][y]>=2?100:0;
        }else for(int y=0;y<100;y++)if(m[7][y]>=2)bank[7][y]=100;
    }
}
#include "search5.hpp"
