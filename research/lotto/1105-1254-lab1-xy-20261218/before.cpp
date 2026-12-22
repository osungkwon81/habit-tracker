#include "study.hpp"
struct Rebuild{
    vector<ifstream> files;vector<int> width;
    Rebuild(string p){
        ifstream entries(last+"runs/recipe.tsv");string k;int n;
        while(entries>>k>>n){files.emplace_back(last+"runs/"+k+"/"+p+".bin",ios::binary);width.push_back(n);}
        assert(files.size()==12);
    }
    void xbank(Bag& b){
        vector<Game> usable;
        for(int i=0;i<files.size();i++){
            Summary meta;assert(files[i].read((char*)&meta,sizeof(meta))&&meta.count==L);
            for(int j=0;j<width[i];j++){
                Game y;assert(files[i].read((char*)&y,sizeof(y)));
                for(U m:y.g)b.put(m);
                if(b.memo.emplace(sortKey(y.g),y.v).second&&ok(y.v,b.d.ref[3].v))usable.push_back(y);
            }
        }
        if(usable.empty())usable.push_back(b.d.ref[3]);
        for(int i=0;i<20000&&b.cards.size()<7800;i++){
            U x=usable[b.rng.roll(usable.size())].g[b.rng.roll(10)],m=0,q=FULL;
            while(bits(m)<6&&q){
                U a=q;
                if(bits(m)<1+(i%4)&&(q&x))a&=x;
                int t=b.rng.roll(bits(a));while(t-->0)a&=a-1;
                int j=low(a);m|=1ULL<<j;q&=~(b.forbid[j]|(1ULL<<j));
            }
            if(bits(m)==6)b.put(m);
        }
        b.fill(0);
    }
};
int main(int argc,char**argv){
    assert(argc==3);ios::sync_with_stdio(false);tables();
    string p=argv[1],folder="../1105-1254-lab1-sf-20261217/runs/"+p;
    Data input(p);Rebuild x(p);
    ifstream a(folder+".in",ios::binary),b(folder+".dat",ios::binary),c("../1105-1254-lab1-ep7-20261218/state/"+p+".ref",ios::binary);
    assert(a&&b&&c&&!filesystem::exists(argv[2]));
    ofstream dest(argv[2],ios::binary);
    for(int t=1105;t<=1254;t++){
        Source s;Baselines r;input.read(s,r,t);
        Row row{};row.seed=s.seed;row.anchor=s.fixed;Plan pl(row);
        Input u{};Output v{};Ref z{};
        assert(a.read((char*)&u,sizeof(u))&&b.read((char*)&v,sizeof(v))&&c.read((char*)&z,sizeof(z)));
        assert(u.seed==s.seed&&u.anchor==s.fixed);
        Scope w(pl,u,v,z);
        bool brute=(p=="2101"&&t==1105);
        auto push=[&](const Pool& cards,int keep,vector<Game> games){
            auto m=scoreRaw(cards,s,keep,brute);verifyGames(games);emit(dest,m);deliver(cards);
        };
        push(w.bank,0,{r[1]});
        Bag xb(s,pl,13,true);x.xbank(xb);push(xb.cards,xb.reserved,{r[2],r[3]});
        Bag y(s,pl,91,false);oldY(y,r);push(y.cards,y.reserved,{r[1],r[2],r[3],r[4]});
    }
    dest.close();cout.flush();assert(dest&&cout);return 0;
}
