#include "common.hpp"
// A six-ball result misses all tickets exactly when none of its 20 triples
// is a subset of a ticket. Pair -> excluded third balls. Count the final
// ball with a population count for each legal five-ball prefix.
struct Exclusion {
    U mask[45][45]{};
    void add(U m){
        for(U a=m;a;a&=a-1){
            int i=low(a);
            for(U b=a&(a-1);b;b&=b-1)mask[i][low(b)]|=m;
        }
    }
    template<class V> void attach(const V& v){for(U m:v)add(m);}
    int exact()const{
        int misses=0;
        for(int a=0;a<40;a++)for(int b=a+1;b<41;b++){
            U cc=(FULL<<0)&(~U(0)<<(b+1))&~mask[a][b];
            while(cc){
                int c=low(cc);cc&=cc-1;
                U dd=cc&~(mask[a][c]|mask[b][c]);
                while(dd){
                    int d=low(dd);dd&=dd-1;
                    U ee=dd&~(mask[a][d]|mask[b][d]|mask[c][d]);
                    while(ee){
                        int e=low(ee);ee&=ee-1;
                        U ff=ee&~(mask[a][e]|mask[b][e]|mask[c][e]|mask[d][e]);
                        misses+=bits(ff);
                    }
                }
            }
        }
        return ALL-misses;
    }
};
template<class V> int byEnumeration(const V& games){
    int count=0;
    for(U set=63;set<=FULL;){
        for(U g:games)if(bits(g&set)>=3){++count;break;}
        U bit=set&-set;U p=set+bit;set=p|(((set^p)>>2)/bit);
    }
    return count;
}
int single(const Ten& g){
    for(int i=0;i<10;i++)for(int j=0;j<i;j++)
        if(bits(g[i]&g[j])>=2){Exclusion x;x.attach(g);return x.exact();}
    return linearArea(g);
}
constexpr int methods=70;
