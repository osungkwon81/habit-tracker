#define INDEPENDENT_ENDINGS
#include "anchor9.hpp"
void Features::load(const History& h,int r){
    for(int w=0;w<12;w++){
        Matrix m{};
        int n=min(r-1,widths[w]);
        int a[8][100]{},b[8][100]{};
        int latest=h[r-1];
        for(int i=1;i<=n;i++){
            int x=h[r-i],prev=i+1<=n?h[r-i-1]:latest;
            int y=x%100,du=wrap(latest%10-prev%10),dt=wrap(digit(latest,1)-digit(prev,1));
            int shifted[]={y,wrap(y/10+dt)*10+wrap(y%10+du),wrap(y+latest-prev,100),wrap(y/10+du)*10+wrap(y%10+dt),
                wrap(y/10+digit(latest,2)-digit(prev,2))*10+y%10,wrap(y/10+dt)*10+y%10,
                wrap(2*(latest%100)-y,100),wrap(y/10+x%10-latest%10)*10+latest%10};
            for(int j=0;j<8;j++)(i<=n/2?a:b)[j][shifted[j]]++;
        }
        for(int t=0;t<8;t++)for(int v=0;v<100;v++){
            double past=a[t][v],earlier=b[t][v];
            if(past>0&&earlier>0)m[t][v]=2*past*earlier/(past+earlier);
        }
        storeMatrix(m,w);
    }
}
#include "search5.hpp"
