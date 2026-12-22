#define main previous_program
#include "../1105-1254-lab1-hybrid-20261217/hybrid.cpp"
#undef main
#include "../1105-1254-lab1-hybrid-20261217/scratch/search.inc"
#include "../1105-1254-lab1-hybrid-20261217/scratch/relabel.inc"
#include "../1105-1254-lab1-sf-20261217/scratch/cross.inc"
#include <map>
#include <tuple>
#include <set>
struct Ref {array<Ten,3> g;array<Score,3> v;};
struct Game {Ten g;Score v;};
static_assert(sizeof(Game)==88&&sizeof(Ref)==264);
inline int retain(const Ten& t,const Ten& ref){
    int k=0;for(U m:t)k+=find(ref.begin(),ref.end(),m)!=ref.end();return k;
}
inline Ten sortKey(Ten t){sort(t.begin(),t.end());return t;}
inline bool ok(Score s,Score q){return s.a>=q.a&&s.j>=q.j;}
struct Scope{
    Plan& pl;
    const Ref& ref;
    Pool bank;
    Exclusion anchored;
    map<Ten,Score> memo;
    int num=0;
    Scope(Plan& p,const Input& x,const Output& o,const Ref& r):pl(p),ref(r){
        Cross core{x,pl,Rng{x.seed^0x1E5BAA9301F4DD75ULL}};core.start();
        for(auto [steps,aff]:array<pair<int,int>,5>{{{1,0},{2,0},{3,0},{1,2500},{2,3400}}})core.add(core.lift(steps,aff));
        PairSearch loc{pl,Rng{x.seed^0x93B78A54FC61D7A4ULL}};loc.setup();
        for(int j:{0,1,4})loc.improve(o.g[j]);
        pl.reset();for(U v:core.bank)assert(seen.add(v));
        for(int i=5;i<=7;i++)core.add(o.g[i]);
        for(U m:loc.pool)core.put(m);
        core.neighbors();
        assert(core.bank.size()==L&&hashCodes(core.bank)==o.fp);
        bank=std::move(core.bank);
        anchored.attach(x.anchor);
        assert(o.g[1]==r.g[0]&&o.s[1].a==r.v[0].a&&o.s[1].j==r.v[0].j);
        for(int k=0;k<3;k++){
            assert(retain(r.g[k],r.g[0])>=7&&linearArea(r.g[k])==r.v[k].a);
            for(U m:r.g[k])assert(seen.present(m)&&pl.disjoint(m));
            memo[sortKey(r.g[k])]=r.v[k];
        }
    }
    Score exact(const Ten& t){
        Ten id=sortKey(t);
        auto z=memo.find(id);if(z!=memo.end())return z->second;
        for(U m:t)assert(bits(m)==6&&m<=FULL&&seen.present(m)&&pl.disjoint(m));
        int own=linearArea(t);
        Exclusion total=anchored;total.attach(t);
        Score out{own,total.exact()};num++;
        memo.emplace(id,out);return out;
    }
};
template<class Fun> int batch(int argc,char** argv,Fun fn){
    assert(argc==3);tables();
    string p=argv[1],f="../1105-1254-lab1-sf-20261217/runs/"+p;
    ifstream in(f+".in",ios::binary),computed(f+".dat",ios::binary),refs("state/"+p+".ref",ios::binary);
    assert(in&&computed&&refs&&!filesystem::exists(argv[2]));
    ofstream dst(argv[2],ios::binary);assert(dst);
    int num=0;auto start=chrono::steady_clock::now();
    for(int r=0;r<150;r++){
        Input x{};Output o{};Ref z{};
        assert(in.read((char*)&x,sizeof(x))&&computed.read((char*)&o,sizeof(o))&&refs.read((char*)&z,sizeof(z)));
        Row row{};row.seed=x.seed;row.anchor=x.anchor;Plan pl(row);
        Scope src(pl,x,o,z);
        fn(src,r,dst);num+=src.num;
    }
    dst.close();assert(dst);
    cout<<p<<" "<<num<<" "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<endl;
    return 0;
}
