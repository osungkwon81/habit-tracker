#include "bank.hpp"
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);tables();assert(argc==2);
    ifstream src(string("state/")+argv[1]+".in",ios::binary);
    for(int t=1105;t<=1254;t++){
        Source d;assert(src.read((char*)&d,sizeof(d))&&d.round==t);
        Row r{};r.r=t;r.p=stoi(argv[1]);r.anchor=d.fixed;r.seed=d.seed;
        Plan pl(r); Bag bag(d,pl,91,false);
        array<U,40> save;assert(cin.read((char*)&save,sizeof(save)));
        for(U x:save)bag.put(x);
        for(U x:save)assert(find(bag.cards.begin(),bag.cards.end(),x)!=bag.cards.end());
        Ten pattern=graph(bag.rng,true);
        while(bag.cards.size()+10<=L){
            auto p=bag.rng.perm(); Ten g;
            for(int i=0;i<10;i++)g[i]=relabel(pattern[i],p);
            bag.append(g);
        }
        while(bag.cards.size()<L)bag.put(bag.rng.draw());
        assert(bag.cards.size()==12000);
        cout.write((char*)bag.cards.data(),12000*sizeof(U));
    }
    cout.flush();assert(cout);return 0;
}
