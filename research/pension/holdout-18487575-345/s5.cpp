#define INDEPENDENT_ENDINGS
#include "anchor5.hpp"
void Features::load(const History& h,int r){
    for(int w=0;w<12;w++){
        int n=min(r-1,widths[w]),s=max(1,n/3),m=min(r-1,n*3);Matrix f{};
        double a[3][140]{};int len[]={s,n,m};
        for(int j=0;j<m;j++){
            int y=h[r-1-j]%100,u=y%10,b=y/10;
            for(int k=0;k<3;k++)if(j<len[k])for(int z:{y,100+u,110+b,120+wrap(b-u),130+(u+b)%10})a[k][z]++;
        }
        double agree[140]{},swing[140]{};
        for(int z=0;z<140;z++){
            double v[3]{};double rate=z<100?.01:.1;
            for(int i=0;i<3;i++)v[i]=(a[i][z]-rate*len[i])/sqrt(rate*(1.-rate)*(10+len[i]));
            if(v[0]*v[1]>0&&v[0]*v[2]>0)agree[z]=copysign(min({abs(v[0]),abs(v[1]),abs(v[2])}),v[0]);
            if((v[0]-v[1])*(v[1]-v[2])>0)swing[z]=v[0]-v[2];
        }
        for(int y=0;y<100;y++){
            int u=100+y%10,t=110+y/10,a=120+wrap(y/10-y%10),b=130+(y/10+y%10)%10;
            f[0][y]=agree[y];f[1][y]=agree[t];f[2][y]=agree[u];f[3][y]=agree[a]+agree[b];
            f[4][y]=swing[y];f[5][y]=swing[t];f[6][y]=swing[a];f[7][y]=swing[b];
        }
        storeMatrix(f,w);
    }
}
#include "search5.hpp"
