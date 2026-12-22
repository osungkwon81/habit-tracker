#include "bank.hpp"
#define main neighborhood_reference
#include "near_pool.cpp"
#undef main
int main(int argc,char** argv){
    assert(argc==5);
    ifstream recipe("runs/recipe.tsv");
    vector<ifstream> files;
    vector<int> widths;
    string tag;int n;
    while(recipe>>tag>>n){
        files.emplace_back("runs/"+tag+"/"+argv[1]+".bin",ios::binary);assert(files.back());widths.push_back(n);
    }
    assert(files.size()>=10);
    return runbank(argc,argv,[&](Bag& b,int mode){
        Step walk(b,7);walk.remember(b.d.ref[3]);walk.remember(b.d.ref[2]);
        vector<Game> usable;
        for(int k=0;k<files.size();k++){
            auto& in=files[k];Summary meta;assert(in.read((char*)&meta,sizeof(meta))&&meta.count==L);
            for(int j=0;j<widths[k];j++){
                Game a;assert(in.read((char*)&a,sizeof(a)));
                for(U x:a.g)b.put(x);
                if(!b.memo.count(sortKey(a.g))){
                    walk.remember(a);
                    if(ok(a.v,b.d.ref[3].v))usable.push_back(a);
                }
            }
        }
        if(usable.empty())usable.push_back(b.d.ref[3]);
        for(int i=0;i<20000&&b.cards.size()<7800;i++){
            auto src=usable[b.rng.roll(usable.size())].g[b.rng.roll(10)];
            U p=0,options=FULL;
            while(bits(p)<6&&options){
                U x=options;
                if(bits(p)<1+(i%4)&&(options&src))x=options&src;
                int step=b.rng.roll(bits(x));while(step-->0)x&=x-1;
                int k=low(x);
                p|=1ULL<<k;options&=~(b.forbid[k]|(1ULL<<k));
            }
            if(bits(p)==6)b.put(p);
        }
        b.fill(0);assert(b.cards.size()==L);
        for(auto& m:walk.scanned)for(U x:m.g)assert(seen.present(x));
        for(int m:{5,0,1,2,5})walk.neighbors(walk.best(m,0));
        for(int guard=0;guard<4;guard++)for(int m=0;m<9;m++)b.offer(walk.scanned[walk.best(m,guard)].g);
    });
}
