#include "adapt.hpp"
struct Multi{
    Shift& z;Rng& rng;
    array<int,12> total{},uses{};
    Multi(Shift& group):z(group),rng(z.p.b.rng){}
    void rotate(int mode,int depth,Game src){
        // Retain the incidence graph and change the assignment of ball labels across multiple tickets.
        auto& b=z.p.b;Ten g=src.g;int f[45]{};
        for(int i=0;i<10;i++)for(U x=g[i];x;x&=x-1)f[low(x)]|=1<<i;
        int best=-10000000;Ten top=g;
        for(int step=0;step<depth;step++){
            int i=rng.roll(45),j=rng.roll(45);
            if(i==j||f[i]==f[j])continue;
            int a=bits(f[i]),c=bits(f[j]),diff=(a-c)*(b.plan.freq[j]-b.plan.freq[i]);
            if(diff>0&&rng.roll(100)>4)continue;
            int changed=f[i]^f[j];
            U flip=(1ULL<<i)|(1ULL<<j);
            bool valid=true;
            for(int r=changed;r;r&=r-1)if(!b.legal(g[low(r)]^flip)){valid=false;break;}
            if(!valid)continue;
            for(int r=changed;r;r&=r-1)g[low(r)]^=flip;
            swap(f[i],f[j]);
            int v=0;
            for(int k=0;k<10;k++){
                v+=z.p.pred.fixed.bonus(g[k]);
                for(U x=g[k];x;x&=x-1)v-=3300*b.plan.freq[low(x)];
            }
            if(v>best){best=v;top=g;}
        }
        State a({top,src.v},z.env);
        a.walk(rng,6000,mode,src.v,mode%2?3200:1250,z.p.todo,false);
    }
    void mutate(int kind){
        for(int j=0;j<12;j++){
            Game src=j<8?z.seed(j):z.initial[rng.roll(z.initial.size())];
            if(kind==133)rotate(j%8,500,src);
            if(kind==134){
                State a(src,z.env);
                vector<Ten> intermediate;
                a.walk(rng,2400,j%2?0:1,z.refs[4].v,2100,intermediate,true);
                for(int t=0;t<3;t++){
                    int w=t==0?7:t==1?0:(j%8);
                    a.walk(rng,2400,w,z.refs[4].v,t==0?5500:t==1?1900:580,z.p.todo,false);
                }
            }
        }
        z.settle(kind==133?251:236,9);
    }
};
int main(int argc,char**argv){
    Next input(argv[1],stoi(argv[3])==133?"NO":"NOP");
    return makeBank(argc,argv,[&](int id,Builder& src,Choices& opt){
        Produce p(src,opt);Shift z(p,input);
        Multi trial(z);trial.mutate(id);
    });
}
