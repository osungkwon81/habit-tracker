#define main first_main
#include "../1105-1254-lab1-hybrid-20261217/hybrid.cpp"
#undef main
#include "../1105-1254-lab1-hybrid-20261217/scratch/search.inc"
#include "../1105-1254-lab1-hybrid-20261217/scratch/relabel.inc"
#include "../1105-1254-lab1-sf-20261217/scratch/cross.inc"
struct Alt {array<Ten,6> g;array<Score,6> s;};
int main(int argc,char**argv){
    tables();string p=argv[1],f="../1105-1254-lab1-sf-20261217/runs/"+p;ifstream in(f+".in",ios::binary),computed(f+".dat",ios::binary);
    assert(in&&computed&&!filesystem::exists("runs/"+p+".bin"));ofstream dst("runs/"+p+".bin",ios::binary);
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

        Alt out{};List list(core.bank,pl);Exclusion anchor;anchor.attach(x.anchor);
        for(int family=0;family<2;family++){
            Ten g=o.g[1];
            bool locked[10]{};
            for(int step=0;step<3;step++){
                int chosen=-1,delta=INT32_MAX,cur[10]{},cap=0;U replacement=0;
                int weight=family?2:1;
                for(int j=0;j<10;j++)if(!locked[j]){
                    cur[j]=pl.conflict(g[j]);
                    for(int k=0;k<10;k++)if(j!=k)cur[j]+=3300*weight*bits(g[j]&g[k]);
                    cap=max(cap,cur[j]);
                }
                for(auto v:list.v){
                    if(chosen>=0&&v.price>=cap+delta)break;
                    int overlap[10],total=0,forced=-1,k=0;
                    for(;k<10;k++){
                        int m=bits(v.m&g[k]);overlap[k]=m;total+=m;
                        if(m>1){if(m==6||forced>=0||locked[k])break;forced=k;}
                    }
                    if(k<10||find(o.g[1].begin(),o.g[1].end(),v.m)!=o.g[1].end())continue;
                    for(int j=0;j<10;j++){
                        if(locked[j]||(forced>=0&&forced!=j))continue;
                        int diff=v.price+3300*weight*(total-overlap[j])-cur[j];
                        if(diff>=delta)continue;
                        if(family){Ten test=g;test[j]=v.m;if(linearArea(test)<o.s[1].a)continue;}
                        delta=diff;chosen=j;replacement=v.m;
                    }
                }
                assert(chosen>=0);locked[chosen]=true;g[chosen]=replacement;
                int idx=family*3+step;out.g[idx]=g;int hit=0;
                for(int u=0;u<idx;u++)if(out.g[u]==g)hit=out.s[u].j;
                if(!hit){Exclusion a=anchor;a.attach(g);hit=a.exact();}
                for(U m:g)assert(seen.present(m));
                out.s[idx]={linearArea(g),hit};
            }
        }
        emit(dst,out);
    }
    dst.close();assert(dst);
}
