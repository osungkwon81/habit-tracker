#pragma once
#include "moves.hpp"
struct Env{
    const Preview& preview;
    const Bag& b;
    U f2[45]{},f3[45]{};
    int mult[45][45]{};
    Env(const Preview& p):preview(p),b(p.b){
        for(U x:b.d.fixed)for(U a=x;a;a&=a-1){
            int i=low(a);
            for(U q=x^(a&-a);q;q&=q-1)mult[i][low(q)]++;
        }
        for(int i=0;i<45;i++)for(int j=0;j<45;j++)if(mult[i][j]>=2){
            f2[i]|=1ULL<<j;if(mult[i][j]>2)f3[i]|=1ULL<<j;
        }
    }
    int acount(int i,U x)const{
        int n=bits(b.forbid[i]&x)+bits(f2[i]&x);
        for(U q=f3[i]&x;q;q&=q-1)n+=mult[i][low(q)]-2;
        return n;
    }
};
struct State{
    Ten g;Score s;const Env& env;
    U lab[45]{};int cnt[45]{};
    State(const Game& a,const Env& e):g(a.g),s(a.v),env(e){for(U x:g)attach(x,1);}
    void attach(U x,int d){
        for(U t=x;t;t&=t-1){
            int i=low(t);lab[i]^=x^(t&-t);cnt[i]+=d;
        }
    }
    U allowed(U h)const{
        U free=FULL^h;
        for(U a=h;a;a&=a-1){int i=low(a);free&=~(lab[i]|env.b.forbid[i]);}
        return free;
    }
    Score estimate(U h,int i)const{
        auto& fix=env.preview.fixed;
        int a=-3300*cnt[i],j=fix.w[i]-3300*env.b.plan.freq[i];
        for(U q=h;q;q&=q-1){
            int k=low(q);a+=64*bits(lab[k]&lab[i]);
            j+=fix.pair[i][k]+64*(env.acount(k,lab[i])+env.acount(i,lab[k]));
        }
        return {a,j+a};
    }
    static inline int value(Score p,const Score& base,int rule){
        int a=p.a-base.a,j=p.j-base.j;
        switch(rule){
            case 0:return 2*j+a;
            case 1:return 5*j+a;
            case 2:return j+a;
            case 3:return a+min(0,j)*4+j/5;
            case 4:return 2*min(a,j)+(a+j)/2;
            case 5:return j*2+min(a,0)*3+a/10;
            case 6:return 3*a+2*j;
            default:return 3*j+2*a;
        }
    }
    static int sample(U x,Rng& rng){
        int k=rng.roll(bits(x));while(k-->0)x&=x-1;
        return low(x);
    }
    void walk(Rng& rng,int steps,int mode,Score base,int temp,vector<Ten>& output,bool shuffleOnly){
        int best=value(s,base,mode);Ten hit=g;
        int bestBound=INT32_MIN;Ten bestSafe=g;
        for(int trial=0;trial<steps;trial++){
            int i=rng.roll(10),x=sample(g[i],rng);
            U a=1ULL<<x,h=g[i]^a;
            attach(g[i],-1);
            U free=allowed(h)&~a;
            auto restore=[&](){attach(g[i],1);};
            int y=-1;int k=-1;
            if(shuffleOnly||rng.roll(5)<2){
                k=rng.roll(9);if(k>=i)k++;
                attach(g[k],-1);
                U valid=(allowed(h)&g[k])&~a;
                if((g[k]&a)||!valid){attach(g[k],1);restore();continue;}
                y=sample(valid,rng);
                if(!(allowed(g[k]^(1ULL<<y))&a)){attach(g[k],1);restore();continue;}
            }else{
                if(!free){restore();continue;}
                y=sample(free,rng);
                if(rng.roll(3)==0){
                    int z=sample(free,rng);
                    if(env.b.plan.freq[z]+cnt[z]<env.b.plan.freq[y]+cnt[y])y=z;
                }
            }
            U c=1ULL<<y;Score before=estimate(h,x),after=estimate(h,y);
            if(k>=0){
                U h2=g[k]^c;
                auto old2=estimate(h2,y),new2=estimate(h2,x);
                before.a+=old2.a;before.j+=old2.j;after.a+=new2.a;after.j+=new2.j;
                if(h&h2){
                    U keep=(h&h2),l=h^keep,r=h2^keep;
                    auto correction=[&](int u,int v){
                        int m=bits(lab[u]&r)+bits(lab[v]&l);
                        return Score{64*m,64*(m+env.acount(u,r)+env.acount(v,l))};
                    };
                    auto c1=correction(x,y),c2=correction(y,x);
                    before.a+=c1.a;before.j+=c1.j;after.a+=c2.a;after.j+=c2.j;
                }
            }
            Score next{s.a+after.a-before.a,s.j+after.j-before.j};
            int utility=value(next,base,mode),delta=utility-value(s,base,mode);
            double t=1.-double(trial)/steps;
            if(delta>=0||rng.roll(1000000)<1000000.*exp(delta/(20+temp*t*t))){
                g[i]=h|c;if(k>=0)g[k]^=a|c;
                s=next;
                if(utility>best){hit=g;best=utility;}
                if(ok(s,base)){
                    int lift=min(s.a-base.a,s.j-base.j)*8+s.j-base.j+(s.a-base.a)/4;
                    if(lift>bestBound){bestSafe=g;bestBound=lift;}
                }
            }
            if(k>=0)attach(g[k],1);restore();
        }
        if(bestBound>INT32_MIN)output.push_back(bestSafe);
        output.push_back(hit);output.push_back(g);
    }
};
static void evolve(Produce& p,int paths,int rounds,int bias){
    Env env(p.pred);auto& r=p.r;
    for(int j=0;j<paths;j++){
        int kind=(j+bias)%8;
        int seed=(j%7<4)?3:j%7==4?2:j%7==5?1:4;
        bool swap=(j%9==8);
        int temp=swap?600:((j%4==0)?1900:j%4==1?5000:j%4==2?540:3400);
        State state(r[seed],env);
        state.walk(p.b.rng,rounds,kind,(j%5? r[3].v:r[1].v),temp,p.todo,swap);
    }
    for(auto& h:p.todo)for(U x:h)p.b.put(x);
}
