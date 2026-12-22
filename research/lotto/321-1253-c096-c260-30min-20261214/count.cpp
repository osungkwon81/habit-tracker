#include <algorithm>
#include <sstream>
#include <chrono>
#include <cstring>
#include <numeric>
#include <cmath>
#define main archived_program
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main

// In each intersection, choose repeated numbers first. Numbers exclusive to
// individual tickets, and numbers in none of them, then form disjoint bins.
struct Shared {
    Mask g[10];
    int n=0,singles[10],remaining[10],outside=0;
    Mask point[30];int excess[30];int m=0;
    int complete(Mask sel,int free) {
        if(free<0)return 0;
        int left=free,mult=1;
        for(int k=0;k<n;k++){
            int need=3-bits(sel&g[k]);need=std::max(0,need);
            left-=need;
            if(left<0 || need>singles[k])return 0;
            remaining[k]=need;
            mult*=choose[singles[k]][need];
        }
        if(!left)return mult;
        int ways[7]={1};int cap=0;
        for(int k=0;k<n;k++){
            int base=remaining[k],size=singles[k];if(!size)continue;
            int next=std::min(left,cap+size-base);
            for(int j=next;j>=0;j--){
                int count=0;
                for(int l=std::max(0,j-cap);l<=std::min(j,size-base);l++)
                    count+=ways[j-l]*choose[size][base+l];
                ways[j]=count;
            }
            cap=next;
        }
        int count=0;
        for(int i=0;i<=cap;i++)count+=ways[i]*choose[outside][left-i];
        return count;
    }
    int enumerate(int start,Mask retained,int free,int slack){
        if(free+slack<0 || free+(m-start)<0)return 0;
        int total=free>=0?complete(retained,free):0;
        if(!slack || free==6)return total;
        for(int j=start;j<m;j++){
            if(slack>=excess[j])total+=enumerate(j+1,retained^point[j],free+1,slack-excess[j]);
        }
        return total;
    }
    int count(const Set& x,int mask){
        Mask all=0,common=0;
        n=m=0;
        for(int v=mask;v;v&=v-1){
            Mask y=x[__builtin_ctz(v)];g[n++]=y;common|=y&all;all|=y;
        }
        int slack=3*n+6-bits(all);
        if(slack<0)return 0;
        int free=6-bits(common);
        if(free+slack<0)return 0;
        outside=45-bits(all);
        for(int i=0;i<n;i++)singles[i]=bits(g[i]&~common);
        for(Mask v=common;v;v&=v-1){
            Mask b=v&-v;
            int deg=-1;for(int i=0;i<n;i++)deg+=!!(g[i]&b);
            if(deg<=slack){point[m]=b;excess[m++]=deg;}
        }
        return enumerate(0,common,free,slack);
    }
};
int countUnion(const Set& a){
    int val=one*10;
    int shared[10][10]{},positive[1024]{},frontier[1024],n=0;
    for(int i=0;i<9;i++)for(int j=i+1;j<10;j++){
        int s=bits(a[i]&a[j]);shared[i][j]=s;val-=pairs[s];
    }
    for(int i=0;i<8;i++)for(int j=i+1;j<9;j++)for(int k=j+1;k<10;k++){
        int x=shared[i][j],y=shared[i][k],z=shared[j][k];
        if(x+y+z<3)continue;
        int t=bits(a[i]&a[j]&a[k]);
        int v=triples[x][y][z][t];
        if(v){
            int code=(1<<i)|(1<<j)|(1<<k);
            frontier[n++]=code;positive[code]=1;val+=v;
        }
    }
    Shared count;
    for(int i=0;i<n;i++){
        int mask=frontier[i],size=__builtin_popcount(mask);
        for(int bit=(1<<(32-__builtin_clz(mask)));bit<1024;bit<<=1){
            int bigger=mask|bit;
            bool ok=true;
            for(int z=mask;z;z&=z-1)if(!positive[bigger^(z&-z)]){ok=false;break;}
            if(!ok)continue;
            int v=count.count(a,bigger);
            if(v){
                val+=(size&1)?-v:v;
                positive[bigger]=1;frontier[n++]=bigger;
            }
        }
    }
    return val;
}
int main(int argc,char** argv){
    if(argc!=5)return 2;
    tables();
    std::ifstream in(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary);
    int width=std::stoi(argv[3]),nums=std::stoi(argv[4]);
    if(!in||!out)return 3;
    Set a;long passed=0;
    while(in.read(reinterpret_cast<char*>(a.data()),sizeof(a))){
        int value=countUnion(a);
        if(passed<nums || (width>0 && passed%width==0)){
            int ref=Layout(a).covered;
            if(value!=ref){std::cerr<<passed<<" "<<value<<" vs "<<ref<<"\n";return 7;}
        }
        assert(value>0 && value<=one*10);
        out.write(reinterpret_cast<char*>(&value),4);
        passed++;
    }
    out.close();return out?0:5;
}
