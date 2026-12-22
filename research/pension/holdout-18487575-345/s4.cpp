#define INDEPENDENT_ENDINGS
#include "anchor2.hpp"
void Features::load(const History& h,int r){
    for(int w=0;w<12;w++){
        int n=min(widths[w],r-1);Matrix m{};
        array<vector<int>,140> periods;
        for(int j=1;j<=n;j++){
            int v=h[r-j]%100;
            for(int z:{v,100+v%10,110+v/10,120+wrap(v/10-v%10),130+(v/10+v%10)%10})periods[z].push_back(j);
        }
        double zscore[140]{},hazard[140]{},reg[140]{};
        for(int z=0;z<140;z++){
            const auto& ages=periods[z];
            int age=ages.empty()?n+1:ages[0];
            double sum=0,sum2=0,lik=0,risk=0;
            for(int j=1;j<int(ages.size());j++){
                int gap=ages[j]-ages[j-1];sum+=gap;sum2+=gap*gap;
                lik+=1./(1+abs(gap-age));risk+=gap>=age;
            }
            int prior=z<100?100:10,count=max(0,int(ages.size())-1);
            double mean=(sum+2*prior)/(2+count);
            double scale=sqrt(max(1.,(sum2+4*prior*prior)/(2+count)-mean*mean));
            zscore[z]=(age-mean)/scale;
            hazard[z]=(lik+1./prior)/(risk+1);
            reg[z]=count?exp(-abs(age-mean)/scale)*count/(count+4):0;
        }
        for(int y=0;y<100;y++){
            int u=100+y%10,t=110+y/10,a=120+wrap(y/10-y%10),b=130+(y/10+y%10)%10;
            m[0][y]=hazard[y];m[1][y]=hazard[t];m[2][y]=hazard[u];
            m[3][y]=reg[u]+reg[t];m[4][y]=reg[a]+reg[b];
            m[5][y]=zscore[u]+zscore[t];m[6][y]=zscore[y];m[7][y]=hazard[a]+hazard[b];
        }
        storeMatrix(m,w);
    }
}
#include "search5.hpp"
