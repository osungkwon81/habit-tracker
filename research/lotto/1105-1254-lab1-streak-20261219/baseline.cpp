#include "../1105-1254-lab1-td-20261218/mix.hpp"
using Saved=array<Game,5>;
Score area(const Ten& g,const Source& a){
  Avoid local{},sum{};sum.attach(a.fixed);
  int v=0,w=a.base;
  for(U x:g){
    v+=local.gain(x);w+=sum.gain(x);
    local.add(x);sum.add(x);
  }
  return {v,w};
}
int main(int argc,char**argv){
 assert(argc==3);tables();ios::sync_with_stdio(false);
 string key=argv[1];auto folder=filesystem::path(argv[2]);
 auto root=folder.parent_path().parent_path();
 ifstream state(root/"state"/(key+".ref"),ios::binary);
 ifstream core(root.parent_path()/"1105-1254-lab1-zpair-20261218"/"state"/(key+".replay.core"),ios::binary);
 assert(core&&state);
 Data data(key);assert(!filesystem::exists(folder/(key+".bin")));
 ofstream out(folder/(key+".bin"),ios::binary);
 for(int t=1105;t<=1254;t++){
    Source s;Baselines ref;data.read(s,ref,t);
    Row row{};row.seed=s.seed;row.anchor=s.fixed;row.p=stoi(key);row.r=t;Plan pl(row);
    Bag b(s,pl,153,false);
    Saved old;assert(state.read((char*)&old,sizeof(old)));
    assert(old[0].g==ref[0].g);
    Set4 a;int k,len;U pre,post;
    auto read=[&](auto& x){assert(core.read((char*)&x,sizeof(x)));};
    read(a);read(pre);read(post);read(k);read(len);
    assert(len>0&&len<1000&&k>0&&k<3000);
    core.seekg(len*sizeof(Game),ios::cur);
    for(int i=0;i<k;i++){U x;read(x);b.put(x);}
    assert(k==b.cards.size());b.rng.s=pre;fillMix(b,840,2);
    assert(b.rng.s==post&&b.cards.size()==12000);
    for(U x:old[4].g)assert(seen.present(x));
    deliver(b.cards);
    Ten u{},v{};Rng rng{s.seed^0xe2adb9cf3217db49ULL},fair{s.seed^0xa76de3184c429156ULL};
    for(int j=0;j<10;j++){
      swap(b.cards[j],b.cards[j+rng.roll(L-j)]);
      u[j]=b.cards[j];U y;
      do{y=fair.draw();}while(find(v.begin(),v.begin()+j,y)!=v.begin()+j||find(s.fixed.begin(),s.fixed.end(),y)!=s.fixed.end());
      v[j]=y;
    }
    for(auto& g:{u,v})emit(out,Game{g,area(g,s)});
 }
 assert(core.peek()==EOF&&state.peek()==EOF);
 out.close();cout.flush();assert(out&&cout);
}
