#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <cstdint>
using namespace std;
using U=uint64_t;
using Ten=array<U,10>;
struct Entry{
    Ten left,right;
    array<U,20> fixed;
    U salt;
    array<U,2440> pool;
};
U shuffleKey(U x){
    x=(x^(x>>30))*0xBF58476D1CE4E5B9ULL;
    x=(x^(x>>27))*0x94D049BB133111EBULL;
    return x^(x>>31);
}
struct State{
    Ten games{};
    int n=0,flow=0;
    U used=0,reused=0;
    bool admit(U card)const{
        for(int t=0;t<n;t++)if(popcount(games[t]&card)>1)return false;
        return true;
    }
    void insert(U card,int load){
        assert(n<10&&admit(card));
        games[n++]=card;flow+=load;reused|=used&card;used|=card;
    }
};
int main(){
    Entry x;
    while(fread(&x,sizeof(x),1,stdin)){
        int weight[2440]{},pairs[2440]{},triples[2440]{};
        for(int j=0;j<2440;j++)for(auto y:x.fixed){
            int n=popcount(x.pool[j]&y);
            weight[j]+=n;pairs[j]+=n*(n-1)/2;triples[j]+=(n>2);
        }
        for(int flip=0;flip<2;flip++)for(int keep:{2,3,5})for(int target:{178,194,204,218,234,250})for(int style=0;style<4;style++){
            U salt=shuffleKey(x.salt+977*flip+keep*509+target*371+style);
            State state;
            for(int j=0;j<keep;j++){
                int source=flip^(j%3==1);int start=shuffleKey(salt+j)%10;
                for(int i=0;i<20;i++){
                    auto& parent=(source^(i>=10))?x.right:x.left;
                    U m=parent[(start+i)%10];if(!state.admit(m))continue;
                    int load=0;for(auto q:x.fixed)load+=popcount(m&q);
                    state.insert(m,load);break;
                }
            }
            int best;
            while(state.n<10){
                int first=shuffleKey(salt+3403*state.n)%2440;best=-1000000000;
                int chosen=-1;
                for(int i=0;i<2440&&(i<112||chosen==-1);i++){
                    int j=(first+i*113)%2440;
                    U m=x.pool[j];if(!state.admit(m))continue;
                    int repeat=popcount(m&state.used),again=popcount(m&state.reused);
                    int loss=abs(target-state.flow-(10-state.n)*weight[j]);
                    int value=-30*loss;
                    if(style==0)value-=48*repeat+105*again;
                    if(style==1)value-=90*pairs[j]+200*triples[j]+45*repeat+100*again;
                    if(style==2)value+=65*pairs[j]-250*triples[j]-140*again;
                    if(style==3)value-=40*pairs[j]+165*triples[j]+180*repeat+340*again;
                    if(value>best){chosen=j;best=value;}
                }
                if(chosen==-1)break;
                state.insert(x.pool[chosen],weight[chosen]);
            }
            auto& selected=state.n==10?state.games:(flip?x.right:x.left);
            assert(fwrite(&selected,sizeof(selected),1,stdout)==1);
        }
    }
    assert(feof(stdin)&&!ferror(stdin));
}
