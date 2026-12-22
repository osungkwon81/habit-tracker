#include "bank.hpp"
int main(int argc,char** argv){
    return runbank(argc,argv,[](Bag& b,int id){
        if(id==9){
            while(b.cards.size()<5700)b.put(b.sample(1));
            b.fill(0);return;
        }
        Ten dense=graph(b.rng,true);
        int price[4]={INT32_MAX,INT32_MAX,INT32_MAX,INT32_MAX};
        Ten best[4]{};int n=0;
        while(b.cards.size()+10<=L){
            Ten model=(id==3)?dense:graph(b.rng,false);
            auto p=b.rng.perm();
            Ten z;int cost=0;
            for(int i=0;i<10;i++){z[i]=relabel(model[i],p);cost+=b.plan.conflict(z[i]);}
            if(!b.append(z))continue;
            int pos=n++%4;
            if(cost<price[pos]){price[pos]=cost;best[pos]=z;}
        }
        b.fill(-1);for(auto& z:best)b.offer(z);
    });
}
