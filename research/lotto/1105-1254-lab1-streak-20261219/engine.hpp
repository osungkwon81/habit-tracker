#pragma once
#include "../1105-1254-lab1-td-20261218/mix.hpp"
using Saved=array<Game,5>;
constexpr int WIDTH=48;
struct Recent {
 ifstream in{"../1105-1254-lab1-coverage-20261217/draws.tsv"};
 int upto=0;
 U past[1255]{};
 int cnt[45]{},recent[45]{},dual[45][45]{};
 void next(int round){
    while(upto<round-1){
       int i,a;assert(in>>i);assert(i==upto+1);
       U x=0;for(int j=0;j<6;j++){assert(in>>a);x|=1ULL<<(a-1);}
       assert(in>>a);assert(bits(x)==6&&!(x&(1ULL<<(a-1))));
       past[++upto]=x;
    }
    assert(upto==round-1);
    memset(cnt,0,sizeof(cnt));memset(dual,0,sizeof(dual));memset(recent,0,sizeof(recent));
    for(int h=0;h<100;h++){
       U g=past[upto-h];
       for(U x=g;x;x&=x-1){
          int k=low(x);cnt[k]++;recent[k]+=(h<16);
          for(U y=x&(x-1);y;y&=y-1){int j=low(y);dual[k][j]++;dual[j][k]++;}
       }
    }
 }
 int feature(U card,int mode)const{
    int score=0;
    if(mode==0)return 0;
    if(mode==1||mode==2)return (mode==1?1:-1)*bits(card&past[upto])*12;
    for(U x=card;x;x&=x-1){
       int k=low(x);
       if(mode==3||mode==4)score+=(mode==3?1:-1)*(recent[k]*4+cnt[k]-22);
       if(mode==5||mode==6)for(U y=x&(x-1);y;y&=y-1)score+=(mode==5?1:-1)*(dual[k][low(y)]-2);
       if(mode==7)score+=recent[k]*6-cnt[k];
    }
    return score;
 }
};
struct Work{
 Bag& bag;
 const Saved& ref;
 const Recent& past;
 vector<Game> variants;
 Rng rng;
 Work(Bag& b,const Saved& a,const Recent& h,U salt):bag(b),ref(a),past(h),rng{b.d.seed^salt}{}
 bool valid(const Ten& g){
    for(int i=0;i<10;i++){
        assert(bits(g[i])==6&&g[i]<=FULL);
        if(find(bag.d.fixed.begin(),bag.d.fixed.end(),g[i])!=bag.d.fixed.end())return false;
        for(int j=0;j<i;j++)assert(bits(g[i]&g[j])<=1);
    }
    return true;
 }
 Game exact(Ten t){assert(valid(t));return Game{t,bag.measure(t)};}
 void append(const Game& a){
    assert(valid(a.g)&&linearArea(a.g)==a.v.a);
    for(U x:a.g)bag.put(x);
    variants.push_back(a);
 }
 void output(ostream& out,const Pool& original,int size){
    assert(variants.size()==size);
    int added=int(bag.cards.size());
    for(auto x:original)bag.put(x);
    assert(bag.cards.size()==L&&added<=2200);
    auto stats=scoreRaw(bag.cards,bag.d,added,false);
    verifyGames(variants);
    emit(out,stats);
    out.write((char*)variants.data(),size*sizeof(Game));
    assert(out);deliver(bag.cards);
 }
};
template<class F>int generate(int argc,char** argv,int size,U salt,F fn){
 assert(argc==3);tables();ios::sync_with_stdio(false);
 string key=argv[1];auto folder=filesystem::path(argv[2]);auto root=folder.parent_path().parent_path();
 ifstream state(root/"state"/(key+".ref"),ios::binary);
 ifstream core(root.parent_path()/"1105-1254-lab1-zpair-20261218"/"state"/(key+".replay.core"),ios::binary);
 assert(core&&state);Data data(key);
 assert(!filesystem::exists(folder/(key+".bin")));ofstream out(folder/(key+".bin"),ios::binary);
 Recent h;
 for(int t=1105;t<=1254;t++){
    Source s;Baselines ref;data.read(s,ref,t);
    Row row{};row.seed=s.seed;row.anchor=s.fixed;row.p=stoi(key);row.r=t;Plan pl(row);
    Bag b(s,pl,153,false);Saved fixed;assert(state.read((char*)&fixed,sizeof(fixed)));
    assert(fixed[0].g==ref[0].g);
    Set4 a;int k,len;U pre,post;
    auto read=[&](auto& x){assert(core.read((char*)&x,sizeof(x)));};
    read(a);read(pre);read(post);read(k);read(len);
    assert(len>0&&len<1000&&k>0&&k<3000);
    core.seekg(len*sizeof(Game),ios::cur);
    for(int i=0;i<k;i++){U x;read(x);b.put(x);}
    assert(k==b.cards.size());b.rng.s=pre;fillMix(b,840,2);
    assert(b.rng.s==post&&b.cards.size()==12000);
    for(U x:fixed[4].g)assert(seen.present(x));
    Pool original;swap(original,b.cards);pl.reset();
    for(U x:fixed[4].g)b.put(x);
    h.next(t);Work w(b,fixed,h,salt);
    fn(w);
    w.output(out,original,size);
 }
 assert(core.peek()==EOF&&state.peek()==EOF);out.close();cout.flush();assert(out&&cout);return 0;
}
