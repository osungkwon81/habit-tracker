#pragma once
#include "domain.hpp"
// Mark third balls that would complete a winning triple in the existing batch.
struct Avoid {
    U forbid[45][45]{};
    void add(U game){
        for(U a=game;a;a&=a-1){
            int i=low(a);
            for(U b=a&(a-1);b;b&=b-1){
                int j=low(b);forbid[i][j]|=game;forbid[j][i]|=game;
            }
        }
    }
    template<class T> void attach(const T& batch){for(U m:batch)add(m);}
    int gain(U game)const{
        int gain=0;
        // Group by the smallest three numbers of the result in game. Later
        // numbers of game remain possible completions, with no double count.
        for(U aa=game;aa;aa&=aa-1){
            int i=low(aa);
            for(U bb=aa&(aa-1);bb;bb&=bb-1){
                int j=low(bb);
                U pair=forbid[i][j];
                for(U cc=bb&(bb-1);cc;cc&=cc-1){
                    int k=low(cc);
                    if((pair>>k)&1)continue;
                    U ban=game^(cc&(cc-1));
                    U available=FULL&~(ban|pair|forbid[i][k]|forbid[j][k]);
                    while(available){
                        int d=low(available);available&=available-1;
                        U remain=available&~(forbid[i][d]|forbid[j][d]|forbid[k][d]);
                        while(remain){
                            int e=low(remain);remain&=remain-1;
                            gain+=bits(remain&~(forbid[i][e]|forbid[j][e]|forbid[k][e]|forbid[d][e]));
                        }
                    }
                }
            }
        }
        return gain;
    }
};
inline int totalViaMarginal(const array<U,20>& a,const Ten& g){
    Avoid x;int count=0;for(U m:a){count+=x.gain(m);x.add(m);}
    for(U m:g){count+=x.gain(m);x.add(m);}
    return count;
}
