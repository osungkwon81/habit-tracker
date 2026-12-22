#include "geometry.hpp"
// Count outcomes for every possible number of winning balls in the 15 repeated slots.
int main(){
 tables();
 for(int i:{0,1}){
    auto ten=direct(i);
    U once=0,twice=0;
    for(U x:ten){twice|=x&once;once|=x;}
    assert(once==FULL && twice==(1ULL<<15)-1);
    int denom[7]{},w[7][7]{};
    for(U set=63;set<=FULL;){
       int count=bits(set&twice),hit=0;
       for(U x:ten)hit=max(hit,bits(set&x));
       for(int n=3;n<=hit;n++)w[count][n]++;
       denom[count]++;
       U bit=set&-set;U p=set+bit;set=p|(((set^p)>>2)/bit);
    }
    int area=0;
    for(int n=0;n<=6;n++){
       assert(denom[n]==C[15][n]*C[30][6-n]);
       area+=w[n][3];
       cout<<i<<' '<<n<<' '<<denom[n]<<' '<<w[n][3]<<' '<<w[n][4]<<' '<<w[n][5]<<' '<<w[n][6]<<endl;
    }
    assert(area==single(ten));
 }
}
