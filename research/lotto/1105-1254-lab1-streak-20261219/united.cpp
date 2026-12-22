#include "../1105-1254-lab1-td-20261218/mix.hpp"
ofstream samples;const Source* current=nullptr;
void observed(const Pool& pool){
    assert(current&&samples);
    Rng rng{current->seed^0xe14578e416c92751ULL};
    Ten g{};Avoid local{},joined{};joined.attach(current->fixed);
    Score v{0,current->base};
    for(int h=0;h<10;h++){
       U x;do{x=pool[rng.roll(12000)];}while(find(g.begin(),g.begin()+h,x)!=g.begin()+h);
       g[h]=x;v.a+=local.gain(x);v.j+=joined.gain(x);
       local.add(x);joined.add(x);
    }
    emit(samples,Game{g,v});deliver(pool);
}
#define deliver observed
#include "engine.hpp"
#undef deliver
int main(int argc,char**argv){
 auto work=filesystem::path(argv[2]).parent_path();
 auto dest=filesystem::path(argv[2])/(string(argv[1])+".random");
 assert(!filesystem::exists(dest));samples.open(dest,ios::binary);assert(samples);
 vector<ifstream> banks;
 for(string tag:{"wheel","repair","forge","steps","crest"}){
    banks.emplace_back(work/tag/(string(argv[1])+".bin"),ios::binary);assert(banks.back());
 }
 return generate(argc,argv,244,0xCD80E3698F55D103ULL,[&](Work& w){
    current=&w.bag.d;
    for(int i:{4,2,1,3})w.append(w.ref[i]);
    for(auto& f:banks){
        Basis s;assert(f.read((char*)&s,sizeof(s))&&s.count==12000);
        for(int h=0;h<WIDTH;h++){
            Game g;assert(f.read((char*)&g,sizeof(g)));
            w.append(g);
        }
    }
 });
}
