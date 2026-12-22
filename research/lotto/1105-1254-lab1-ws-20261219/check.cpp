#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
using U=uint64_t;
using namespace std;
int choose_[46][7];
constexpr int total=8145060,words=(total+63)/64;
constexpr U full=(U(1)<<45)-1;
using Field=vector<U>;
using Ten=array<U,10>;
template<class T>inline void pull(T& x){assert(fread(&x,sizeof(x),1,stdin)==1);}
template<int k,typename F>inline void combinations(U pool,U taken,const F& fn){
    if constexpr(!k)fn(taken);
    else for(;pool;pool&=pool-1)combinations<k-1>(pool&(pool-1),taken|(pool&-pool),fn);
}
void mark(Field& a,U m){
    assert(__builtin_popcountll(m)==6 && !(m&~full));
    auto add=[&](U x){
        int pos=0;
        for(int i=1;i<=6;i++){pos+=choose_[__builtin_ctzll(x)][i];x&=x-1;}
        a[pos>>6]|=U(1)<<(pos&63);
    };
    combinations<3>(m,0,[&](U x){combinations<3>(full^m,x,add);});
    combinations<4>(m,0,[&](U x){combinations<2>(full^m,x,add);});
    combinations<5>(m,0,[&](U x){combinations<1>(full^m,x,add);});
    add(m);
}
int main(){
    for(int i=0;i<46;i++){
        choose_[i][0]=1;
        if(i)for(int j=1;j<=6;j++)choose_[i][j]=choose_[i-1][j]+choose_[i-1][j-1];
    }
    assert(choose_[45][6]==total);
    Field base(words),self(words);
    int qty;
    while(fread(&qty,sizeof(qty),1,stdin)){
        assert(qty>=1&&qty<100);
        int ref;pull(ref);
        array<U,20> g;pull(g);
        fill(base.begin(),base.end(),0);
        for(U x:g)mark(base,x);
        int n=0;
        for(auto w:base)n+=__builtin_popcountll(w);
        assert(n==ref);
        for(int h=0;h<qty;h++){
            Ten cards;pull(cards);fill(self.begin(),self.end(),0);
            for(int i=0;i<10;i++){
                for(int j=0;j<i;j++)assert(__builtin_popcountll(cards[i]&cards[j])<=1);
                for(auto y:g)assert(y!=cards[i]);
                mark(self,cards[i]);
            }
            int own=0,combined=0;
            for(int i=0;i<words;i++){
                own+=__builtin_popcountll(self[i]);combined+=__builtin_popcountll(self[i]|base[i]);
            }
            int out[2]={own,combined};
            assert(fwrite(out,sizeof(out),1,stdout)==1);
        }
    }
    assert(feof(stdin)&&!ferror(stdin));
}
