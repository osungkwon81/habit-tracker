#pragma once
#include "../1105-1254-lab1-l7273-20261218/increment.hpp"
struct Source { U seed; array<U,20> fixed; int base,round; array<Game,4> ref; };
static_assert(sizeof(Source)==528);
struct Summary{array<U,2> hash;int count,foundation;};
struct Bag{
    const Source& d;
    Plan& plan;
    Pool cards;
    Rng rng;
    U forbid[45]{};
    int reserved=0;
    map<Ten,Score> memo;
    vector<Game> list;
    Bag(const Source& q,Plan& p,int id,bool protect):d(q),plan(p),rng{q.seed^(0x8bc432d8ec6e14edULL*U(id+1))}{
        plan.reset();cards.reserve(L);
        for(U t:q.fixed)for(U a=t;a;a&=a-1)forbid[low(a)]|=t;
        if(protect){
            for(int i=3;i>=1;i--){
                auto g=d.ref[i];for(U a:g.g)put(a);
                memo[sortKey(g.g)]=g.v;
            }
            reserved=int(cards.size());assert(reserved<=30);
        }
    }
    void put(U x){
        if(cards.size()<L&&seen.add(x))cards.push_back(x);
    }
    bool append(const Ten& g){
        if(cards.size()+10>L)return false;
        for(U x:g)if(seen.present(x))return false;
        for(U x:g){assert(seen.add(x));cards.push_back(x);}
        return true;
    }
    bool legal(U x)const{
        while(x){int i=low(x);x&=x-1;if(x&forbid[i])return false;}
        return true;
    }
    U sample(int bias){
        for(int attempts=0;attempts<200;attempts++){
            U x=0,avail=FULL;
            for(int i=0;i<6&&avail;i++){
                int len=bits(avail);
                int b=-1,bc=100000;
                for(int j=0;j<=bias;j++){
                    int u=rng.roll(len);U r=avail;
                    while(u-->0)r&=r-1;
                    int n=low(r);
                    int score=plan.freq[n]*8+(bias?rng.roll(10):0);
                    if(score<bc){bc=score;b=n;}
                }
                x|=1ULL<<b;avail&=~(forbid[b]|(1ULL<<b));
            }
            if(bits(x)==6)return x;
        }
        throw runtime_error("independent ticket generation failed");
    }
    void fill(int mode){
        for(int it=0;cards.size()<L;it++){
            if(it>=400000)throw runtime_error("pool generation limit");
            put(mode<0?rng.draw():sample(mode));
        }
    }
    Score measure(const Ten& g){
        auto key=sortKey(g);auto found=memo.find(key);
        if(found!=memo.end())return found->second;
        int a=linearArea(g),j=d.base;
        Avoid y;y.attach(d.fixed);
        for(U m:g){j+=y.gain(m);y.add(m);}
        return memo.emplace(key,Score{a,j}).first->second;
    }
    void offer(Ten g){
        for(U v:g)assert(seen.present(v)&&bits(v)==6&&find(d.fixed.begin(),d.fixed.end(),v)==d.fixed.end());
        list.push_back({g,measure(g)});
    }
    void common(){
        assert(cards.size()==12000);
        List q(cards,plan);
        for(int w:{1,2,3,5,9}){
            Ten s=q.greedy(w);
            offer(s);offer(q.refine(s,w,0,false));
        }
    }
    void finish(ostream& out,int expected){
        common();
        assert(list.size()==expected);
        Summary h{hashCodes(cards),int(cards.size()),reserved};emit(out,h);
        out.write((char*)list.data(),list.size()*sizeof(Game));
        cout.write((char*)cards.data(),cards.size()*sizeof(U));
        assert(out&&cout);
    }
};
template<class F> int runbank(int argc,char** argv,F create){
    assert(argc==5);ios::sync_with_stdio(false);tables();
    int p=stoi(argv[1]),type=stoi(argv[2]),cols=stoi(argv[3]);
    ifstream in("state/"+to_string(p)+".in",ios::binary);
    assert(in&&!filesystem::exists(argv[4]));ofstream out(argv[4],ios::binary);assert(out);
    for(int t=1105;t<=1254;t++){
        Source d{};
        assert(in.read((char*)&d,sizeof(d))&&d.round==t);
        assert(d.seed==((0x4449524543543235ULL+U(p)*0x1D2BA63ULL)^(U(t)*1000003ULL)));
        Row r{};r.r=t;r.p=p;r.anchor=d.fixed;r.seed=d.seed;
        Plan plan(r);Bag bag(d,plan,type,type!=0);
        create(bag,type);
        bag.finish(out,cols);
    }
    assert(in.peek()==EOF);
    out.close();cout.flush();assert(out&&cout);
    return 0;
}
