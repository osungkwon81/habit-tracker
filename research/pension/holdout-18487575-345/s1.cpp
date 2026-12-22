#include "first.hpp"
void Features::load(const History& h,int r){
    for(int w=0;w<12;w++){
        int n=min(widths[w],r-1);Matrix m{};
        int units[10]{},tens[10]{},offset[10]{},sum[10]{},gap[10]{};
        fill_n(gap,10,n);m[2].fill(n);
        for(int i=0;i<n;i++){
            int x=h[r-1-i]%100,u=x%10,v=x/10;
            m[0][x]++;m[1][x]+=exp(-3.*i/n);m[2][x]=min(double(i),m[2][x]);
            units[u]++;tens[v]++;offset[wrap(v-u)]++;sum[(v+u)%10]++;gap[v]=min(gap[v],i);
        }
        for(int x=0;x<100;x++){
            int u=x%10,v=x/10;
            m[3][x]=tens[v];m[4][x]=gap[v];m[5][x]=offset[wrap(v-u)];m[6][x]=sum[(v+u)%10];
            m[7][x]=m[0][x]-double(units[u]*tens[v])/n;
        }
        storeMatrix(m,w);
    }
}
#include "search5.hpp"
