#include "engine.hpp"
#define main inheritedWheel
#include "wheel.cpp"
#undef main
int main(int argc,char**argv){
 assert(argc==3);tables();
 int panel=stoi(argv[1]);auto context=fixed(panel);
 assert(!filesystem::exists(argv[2]));ofstream out(argv[2],ios::binary);assert(out);
 Recent hist;
 for(auto& row:context){
    hist.next(row.r);
    Plan pl(row);Source s{};s.seed=row.seed;s.round=row.r;s.fixed=row.anchor;
    Avoid fixedSet;
    for(auto x:s.fixed){s.base+=fixedSet.gain(x);fixedSet.add(x);}
    Bag bag(s,pl,240,false);
    Saved stock{};Work w(bag,stock,hist,0x5BC6A2367868CA71ULL);
    Avoid local,total=fixedSet;Score old{0,s.base};
    for(auto x:row.old){
        bag.put(x);old.a+=local.gain(x);old.j+=total.gain(x);total.add(x);local.add(x);
    }
    assert(bag.cards.size()==10);
    Arranger assign(w);
    for(int h=0;h<16;h++){
        Ten st=graph(w.rng,true);
        auto next=w.exact(assign.fit(st,h%8,8));
        assert(next.v.a==1875065);w.append(next);
    }
    bag.reserved=bag.cards.size();bag.fill(-1);auto basis=scoreRaw(bag.cards,s,bag.reserved,false);
    verifyGames(w.variants);
    emit(out,s.base);emit(out,basis);emit(out,Game{row.old,old});
    for(auto& g:w.variants)emit(out,g);
 }
 out.close();assert(out);
}
