#include "engine.hpp"
struct Staircase {
    Work& w;
    Ten cache[16]{};
    Staircase(Work& v):w(v){}
    void make(int e,int dir){
        Search x{w.bag.plan,Rng{w.rng.next()}};
        x.bound=0;x.edge=e;
        for(int i=0;i<45;i++)x.multiplier[i]=3300*w.bag.plan.freq[i];
        auto profile=x.profile();
        for(int h=0;h<10||x.best.a==0;h++){
            assert(h<=80);
            Ten st;
            if(e==15&&dir==0)st=graph(w.rng,true);
            else if(dir==1&&h%3==0)st=structure(e,w.rng);
            else if(dir==2&&h%3==0&&cache[e-15][0])st=cache[e-15];
            else st=x.propose(profile);
            x.improve(x.rename(st),750,dir==0);
        }
        auto g=x.best.t;assert(edges(g)==e&&x.best.a==linearArea(g));
        auto best=w.exact(g);
        if(dir==0)cache[e-15]=g;
        w.bag.plan.reset();
        for(U c:w.bag.cards)assert(seen.add(c));
        w.append(best);
    }
};
int main(int argc,char**argv){
 return generate(argc,argv,48,0x9AE6173C814BB29AULL,[](Work& w){
    Staircase sweep(w);
    for(int i=15;i<=30;i++)for(int j:{0,1,2})sweep.make(i,j);
 });
}
