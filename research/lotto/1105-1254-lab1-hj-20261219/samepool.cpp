#include <cstdint>
#include <cstdio>
#include <array>
#include <bit>
#include <cassert>
#include <algorithm>
using namespace std;
using U=uint64_t;
using Ten=array<U,10>;
struct Input {U salt;array<U,20> parents;Ten held;array<U,12000> pool;};
U draw(U& x) {
    U z=(x+=0x9e3779b97f4a7c15ULL);
    z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;
    return z^(z>>31);
}
int main(){
    Input row;
    while(fread(&row,sizeof(row),1,stdin)){
        Ten keep{};int n=0;
        for(U x:row.held)if(x){
            assert(find(row.parents.begin(),row.parents.end(),x)!=row.parents.end());
            keep[n++]=x;
        }
        assert(n>0&&n<10);
        for(int j=0;j<32;j++){
            U start=row.salt^0x36db60a9f83c4110ULL^(U(j+1)*0xd1342543de82ef95ULL);
            for(int v=0;v<2;v++){
                U s=start;
                Ten g=keep;int size=v?0:n;
                for(int iter=0;iter<4096 && size<10;iter++){
                    U a=draw(s);
                    if(a<(U(0)-12000)%12000)continue;
                    U x=row.pool[a%12000];
                    if(find(row.parents.begin(),row.parents.end(),x)!=row.parents.end())continue;
                    bool good=true;
                    for(int i=0;i<size;i++)if(popcount(g[i]&x)>1){good=false;break;}
                    if(good)g[size++]=x;
                }
                assert(size==10);
                assert(fwrite(g.data(),sizeof(U),10,stdout)==10);
            }
        }
    }
    assert(feof(stdin)&&!ferror(stdin));
}
