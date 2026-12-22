#pragma once
#include "fill.hpp"
#define main former_project
#include "../1105-1254-lab1-pool-20261218/project.cpp"
#undef main
struct Preview {
    const Bag& b;Margins fixed;
    Preview(const Bag& x):b(x){
        if(b.d.round==1105)for(int i=1;i<6;i++)for(int j=0;j<4;j++)Margins::triple[i][j]=Margins::extra(i,j);
        for(int i=0;i<20;i++)for(int j=0;j<i;j++)fixed.attach(b.d.fixed[i],b.d.fixed[j]);
    }
};
struct Cost{
    Margins est,own;
    const Bag& b;
    U ban[45]{};
    int use[45]{};
    Ten other;int skip,skip2;
    Cost(const Preview& p,const Ten& g,int i,int j):est(p.fixed),b(p.b),other(g),skip(i),skip2(j){
        for(int d=0;d<45;d++)ban[d]=b.forbid[d]|(1ULL<<d);
        for(int k=0;k<10;k++)if(k!=i&&k!=j){
            for(U a=g[k];a;a&=a-1){int d=low(a);ban[d]|=g[k];use[d]++;}
            for(U a:b.d.fixed)est.attach(a,g[k]);
            for(int l=0;l<k;l++)if(l!=i&&l!=j){est.attach(g[l],g[k]);own.attach(g[l],g[k]);}
        }
    }
    U allow(U g)const{U f=FULL;for(;g;g&=g-1)f&=~ban[low(g)];return f;}
    Score project(U x)const{
        int a=0,j=0;
        for(U q=x;q;q&=q-1){int k=low(q);a+=use[k];j+=b.plan.freq[k];}
        return {own.bonus(x)-3300*a,est.bonus(x)-3300*(j+a)};
    }
    Score together(U x,U y)const{
        auto a=project(x),b0=project(y);
        int d=a.a+b0.a,e=a.j+b0.j;
        if(U h=x&y){
            d-=3300;e-=3300;x^=h;y^=h;
            for(U m:b.d.fixed)if((m&x)&&(m&y))e+=64;
            for(int i=0;i<10;i++)if(i!=skip&&i!=skip2&&(other[i]&x)&&(other[i]&y)){d+=64;e+=64;}
        }
        return {d,e};
    }
};
struct Variant{int a,j;Ten g;};
struct Frontier{
    vector<Variant> data;
    void push(int a,int j,const Ten& g){
        if(a<-4000||j<-4200)return;
        for(auto& x:data)if(x.a>=a&&x.j>=j)return;
        data.erase(remove_if(data.begin(),data.end(),[&](const auto& x){return a>=x.a&&j>=x.j;}),data.end());
        data.push_back({a,j,g});
    }
    void collect(Bag& b,vector<Ten>& opts){
        for(auto& v:data){for(U x:v.g)b.put(x);opts.push_back(v.g);}
    }
};
struct Produce{
    Builder& source;Choices& opt;Bag& b;const Baselines& r;Preview pred;
    vector<Ten> todo;
    Produce(Builder& s,Choices& p):source(s),opt(p),b(s.b),r(s.r),pred(b){s.start();}
    void individual(int seed,int range){
        auto g=r[seed].g;
        for(int i=0;i<10;i++){
            Cost z(pred,g,i,-1);auto now=z.project(g[i]);Frontier f;
            auto test=[&](U x){
                if(x==g[i])return;
                auto v=z.project(x);
                Ten h=g;h[i]=x;
                f.push(v.a-now.a,v.j-now.j,h);
            };
            for(U a=g[i];a;a&=a-1){
                U keep=g[i]^(a&-a);
                for(U q=z.allow(keep)&~g[i];q;q&=q-1)test(keep|(q&-q));
                if(range>=2)for(U c=a&(a-1);c;c&=c-1){
                    U y=keep^(c&-c);
                    for(U q=z.allow(y)&~g[i];q;q&=q-1)
                        for(U e=(q&(q-1))&~z.ban[low(q)];e;e&=e-1)test(y|(q&-q)|(e&-e));
                }
            }
            f.collect(b,todo);
        }
    }
    void paired(int seed,bool extra){
        Ten g=r[seed].g;
        array<Frontier,10> best;
        for(int i=0;i<10;i++)for(int j=0;j<i;j++){
            U x=g[i],y=g[j],high=x&~y,low0=y&~x;
            vector<pair<U,U>> possible;
            auto valid=[&](U p,U m){for(;m;m&=m-1)if((b.forbid[low(m)]&p))return false;return true;};
            for(U a=high;a;a&=a-1)for(U c=low0;c;c&=c-1){
                U e=a&-a,d=c&-c;
                if(valid(x^e,d)&&valid(y^d,e))possible.emplace_back(e,d);
                if(extra)for(U u=a&(a-1);u;u&=u-1)for(U v=c&(c-1);v;v&=v-1){
                    U w=e|(u&-u),q=d|(v&-v);
                    if(valid(x^w,q)&&valid(y^q,w))possible.emplace_back(w,q);
                }
            }
            if(possible.empty())continue;
            Cost z(pred,g,i,j);auto now=z.together(x,y);
            for(auto [a,c]:possible){
                if((z.allow(x^a)&c)!=c||(z.allow(y^c)&a)!=a)continue;
                Ten v=g;v[i]^=a|c;v[j]^=a|c;auto next=z.together(v[i],v[j]);
                best[i].push(next.a-now.a,next.j-now.j,v);
            }
        }
        for(auto& f:best)f.collect(b,todo);
    }
    void finish(int k,int n){
        assert(b.cards.size()<3000);
        source.cyclic(k,n);
        for(auto& h:todo)opt.measure(h);
        opt.scan(r[3],2);opt.scan(r[2],2);
    }
};
