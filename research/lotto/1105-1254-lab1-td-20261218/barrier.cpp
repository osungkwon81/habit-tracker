#include "frontier.hpp"
struct Transit{
    State x;
    Rng& rng;
    int w;Score target;
    int issues=0;
    int value(Score v){
        int a=v.a-target.a,j=v.j-target.j;
        return a*10+j*w;
    }
    int collision(U h,int b){
        return bits(h&x.env.b.forbid[b]);
    }
    bool move(int turn,int heat,int fee){
        int i=rng.roll(10);
        int s=State::sample(x.g[i],rng);U a=U(1)<<s,h=x.g[i]^a;
        bool swap=(turn%4<2);int t,k=-1;U z=0;
        if(swap){
            k=rng.roll(9);if(k>=i)++k;
            if(x.g[k]&a)return false;
            t=State::sample(x.g[k],rng);
        }else{
            t=rng.roll(45);
            if(turn%4==3){
                int y=rng.roll(45);
                if(x.env.b.plan.freq[y]+x.cnt[y]<x.env.b.plan.freq[t]+x.cnt[t])t=y;
            }
        }
        U b=U(1)<<t;
        if((x.g[i]&b))return false;
        if(swap)z=x.g[k]^b;
        if(!swap&&(h&x.lab[t]))return false;
        if(swap&&((h&x.lab[t]&~z)||(z&x.lab[s]&~h)))return false;
        int diff=collision(h,t)-collision(h,s);
        if(swap)diff+=collision(z,s)-collision(z,t);
        if(diff+issues>2||fee>500000&&diff>0)return false;
        x.attach(x.g[i],-1);
        auto before=x.estimate(h,s);
        if(swap){
            x.attach(x.g[k],-1);auto old=x.estimate(z,t),nx=x.estimate(z,s);
            before.a+=old.a-nx.a;before.j+=old.j-nx.j;
            x.attach(z|a,1);
        }
        auto after=x.estimate(h,t);
        Score next{x.s.a+after.a-before.a,x.s.j+after.j-before.j};
        int d=value(next)-value(x.s)-diff*fee;
        bool good=d>=0||(d> -heat*13&&rng.roll(1000000)<1000000.*exp(double(d)/heat));
        if(good){
            issues+=diff;x.g[i]=h|b;
            if(swap)x.g[k]=z|a;
            x.s=next;
        }else if(swap){
            x.attach(z|a,-1);
            x.attach(x.g[k],1);
        }
        x.attach(x.g[i],1);
        return good;
    }
    void run(int n,int temperature,vector<Ten>& batch){
        int peak=value(x.s),stable=INT32_MIN;
        Ten best=x.g,second=x.g;
        for(int i=0;i<n;i++){
            double a=double(i)/n;
            int temp=460+int(temperature*(1-a)*(1-a));
            int rate=(a<.56?int(6000+73000*a):a<.78?112000:1200000);
            if(!move(i,temp,rate)||issues)continue;
            int score=value(x.s);
            if(score>peak){peak=score;best=x.g;}
            int v=min(x.s.a-target.a,x.s.j-target.j);
            if(v>stable){stable=v;second=x.g;}
        }
        batch.push_back(best);
        if(stable>INT32_MIN)batch.push_back(second);
        if(!issues)batch.push_back(x.g);
    }
};
int main(int argc,char**argv){
    Parents prior(argv,"VWZA");
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Produce p(b,opt);Shift q(p,prior.first.src);prior.combine(q);
        auto& r=prior.first.ref;
        Score tgt{max(r[2].v.a,r[3].v.a),max(r[2].v.j,r[3].v.j)};
        int wt[]={30,26,35,30,28,34,40,22,60,20,30,30};
        for(int j=0;j<12;j++){
            auto seed=j==0?r[2]:j==1?r[3]:j%4==0?q.initial[p.b.rng.roll(q.initial.size())]:q.seed(j%7);
            for(U x:seed.g)assert(p.b.legal(x));
            Transit walk{State(seed,q.env),p.b.rng,wt[j],tgt};
            walk.run(21000, j%3==0?14500:j%3==1?28000:54000,p.todo);
        }
        for(auto& h:p.todo)for(U x:h)assert(p.b.legal(x));
        install(p);
        fillMix(p.b,2100,3);
        compareNow(p,r,true,4);
    });
}
