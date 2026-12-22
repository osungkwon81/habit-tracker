#pragma once
#include "../1105-1254-lab1-xy-20261218/adapt.hpp"
using Set4=array<Game,4>;
struct Start{
    Next src;ifstream data;
    Start(char** argv):src(argv[1],"T"),data(filesystem::path(argv[2]).parent_path().parent_path().parent_path()/"state"/(string(argv[1])+".td"),ios::binary){assert(data);}
    Set4 ref;
    void get(Produce& p){
        assert(data.read((char*)&ref,sizeof(ref)));
        assert(ref[0].g==p.r[0].g&&ref[1].g==p.r[3].g);
        for(int j:{2,3}){
            assert(p.b.memo.count(sortKey(ref[j].g)));
            for(U x:ref[j].g)assert(seen.present(x));
        }
    }
};
// Change the dispersion of the source by varying the number of draws made within a fixed subset.
void fillMix(Bag& b,int n,int kind){
    b.reserved=int(b.cards.size());assert(b.reserved<3000);
    auto& rng=b.rng;
    auto perm=rng.perm();
    if(kind==1)stable_sort(perm.begin(),perm.end(),[&](U x,U y){return b.plan.freq[low(x)]<b.plan.freq[low(y)];});
    int want=int(b.cards.size())+n;
    while(int(b.cards.size())<want){
        U x=0;
        if(kind==2){
            int t=rng.roll(5);
            for(int k=0;k<2;k++)x|=perm[2*t+k];
            while(bits(x)<6)x|=perm[rng.roll(45)];
        }else if(kind==3){
            int first=rng.roll(3)*15;
            while(bits(x)<6)x|=perm[first+rng.roll(15)];
        }else{
            int take=kind==1?24:22;
            while(bits(x)<6)x|=perm[rng.roll(take)];
        }
        b.put(x);
    }
    b.fill(-1);
}
void join(Bag& b,Choices& choices,const Game& x,const Game& y){
    int count=0;
    for(int mask=1;mask<1023;mask++){
        int len=__builtin_popcount(mask);if(len>5)continue;
        Ten z=x.g;
        int n=10-len;
        bool used[10]{};
        vector<int> order;
        for(int i=0;i<10;i++)if(mask>>i&1)order.push_back(i);
        bool diff=false;
        for(int k:order){
            int best=INT32_MAX,at=-1;
            for(int j=0;j<10;j++)if(!used[j]){
                U t=y.g[j];int val=0;
                if(t==x.g[k])continue;
                bool ok=true;
                for(int i=0;i<10;i++)if(!(mask>>i&1)||i<k){
                    int h=bits(z[i]&t);
                    if(h>1){ok=false;break;}
                    val+=h;
                }
                if(!ok)continue;
                for(U u=t;u;u&=u-1)val+=b.plan.freq[low(u)];
                if(val<best){best=val;at=j;}
            }
            if(at<0)break;
            used[at]=true;z[k]=y.g[at];diff|=z[k]!=x.g[k];n++;
        }
        if(n!=10||!diff||b.memo.count(sortKey(z)))continue;
        int d=0;for(int i=0;i<10;i++){
            for(int j=0;j<i;j++)d+=bits(z[i]&z[j]);
            for(U u=z[i];u;u&=u-1)d+=b.plan.freq[low(u)];
        }
        auto cost=[&](const Ten& g){
            int c=0;
            for(int i=0;i<10;i++){
                for(int j=0;j<i;j++)c+=bits(g[i]&g[j]);
                for(U u=g[i];u;u&=u-1)c+=b.plan.freq[low(u)];
            }
            return c;
        };
        if(d<=max(cost(x.g),cost(y.g))+1){
            choices.measure(z);
            if(++count>=4)return;
        }
    }
}
void install(Produce& p){
    for(auto& z:p.todo)for(U x:z)p.b.put(x);
}
void compareNow(Produce& p,const Set4& r,bool cross,int budget){
    for(auto& g:p.todo)p.opt.measure(g);
    p.opt.scan(r[2],budget);
    if(sortKey(r[2].g)!=sortKey(r[3].g)){
        p.opt.scan(r[3],budget);
        if(cross){join(p.b,p.opt,r[2],r[3]);join(p.b,p.opt,r[3],r[2]);}
    }
}
