#define main first_main
#include "../1105-1254-lab1-hybrid-20261217/hybrid.cpp"
#undef main
#include "../1105-1254-lab1-hybrid-20261217/scratch/search.inc"
#include "../1105-1254-lab1-hybrid-20261217/scratch/relabel.inc"
#include "scratch/cross.inc"
struct Alt {array<Ten,4> g;array<Score,4> s;int count,unused;};
int main(int argc,char**argv){
    tables();string p=argv[1],f="runs/"+p;ifstream in(f+".in",ios::binary),computed(f+".dat",ios::binary);
    assert(in&&computed&&!filesystem::exists(f+".alt"));ofstream dst(f+".alt",ios::binary);
    for(int r=0;r<150;r++){
        Input x{};Output o{};assert(in.read((char*)&x,sizeof(x))&&computed.read((char*)&o,sizeof(o)));
        Row row{};row.seed=x.seed;row.anchor=x.anchor;Plan pl(row);
        Cross core{x,pl,Rng{x.seed^0x1E5BAA9301F4DD75ULL}};core.start();
        for(auto [steps,aff]:array<pair<int,int>,5>{{{1,0},{2,0},{3,0},{1,2500},{2,3400}}})core.add(core.lift(steps,aff));
        PairSearch loc{pl,Rng{x.seed^0x93B78A54FC61D7A4ULL}};loc.setup();
        for(int j:{0,1,4})loc.improve(o.g[j]);
        pl.reset();for(U v:core.bank)assert(seen.add(v));
        for(int i=5;i<=7;i++)core.add(o.g[i]);
        for(U m:loc.pool)core.put(m);
        core.neighbors();assert(hashCodes(core.bank)==o.fp);
        Ten t=o.g[0];int uses[45]{};
        for(U m:t)for(;m;m&=m-1)uses[low(m)]++;
        vector<pair<int,Ten>> cand;
        for(int j=0;j<10;j++)for(U a=t[j];a;a&=a-1)for(U b=FULL^t[j];b;b&=b-1){
            if(uses[low(a)]-uses[low(b)]!=2)continue;
            U u=t[j]^(a&-a)^(b&-b);
            bool ok=true;for(int k=0;k<10;k++)if(k!=j&&bits(t[k]&u)>1){ok=false;break;}
            if(!ok||!pl.disjoint(u)||!seen.present(u))continue;
            Ten alt=t;alt[j]=u;if(alt==o.g[1])continue;
            cand.emplace_back(pl.conflict(u)-pl.conflict(t[j]),alt);
        }
        int n=min(4,(int)cand.size());partial_sort(cand.begin(),cand.begin()+n,cand.end());
        Exclusion fixed;fixed.attach(x.anchor);Alt z{};z.count=n;
        for(int i=0;i<4;i++){
            if(i>=n){z.g[i]=o.g[1];z.s[i]=o.s[1];continue;}
            z.g[i]=cand[i].second;Exclusion merged=fixed;merged.attach(z.g[i]);
            z.s[i]={linearArea(z.g[i]),merged.exact()};
        }
        emit(dst,z);
    }
    dst.close();assert(dst);
}
