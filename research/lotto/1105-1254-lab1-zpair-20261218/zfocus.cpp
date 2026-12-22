#include "../1105-1254-lab1-td-20261218/mix.hpp"
#include <unordered_set>
using Five=array<U,5>;
struct History{
 ifstream in{"../1105-1254-lab1-coverage-20261217/draws.tsv"};
 int upto=0,count[45][45]{};U past[100]{};
 void mark(U x,int sign){
    for(U y=x;y;y&=y-1)for(U z=y&(y-1);z;z&=z-1){
      count[low(y)][low(z)]+=sign;
      count[low(z)][low(y)]+=sign;
    }
 }
 void next(int t){
    while(upto<t-1){
      int idx,ball;assert(in>>idx);assert(idx==upto+1);
      U x=0;for(int h=0;h<6;h++){assert(in>>ball);x|=1ULL<<(ball-1);}
      assert(in>>ball);assert(bits(x)==6);
      mark(past[upto%100],-1);mark(x,1);past[upto%100]=x;upto++;
    }
    assert(upto==t-1);
 }
};
Five choose(int mode,const array<U,45>& a,History& past,Bag& b){
 Five pairs{};
 if(!mode){for(int i=0;i<5;i++)pairs[i]=a[2*i]|a[2*i+1];return pairs;}
 int usage[45]{};
 for(auto x:b.cards)for(;x;x&=x-1)++usage[low(x)];
 vector<pair<int,U>> v;
 for(int i=0;i<45;i++)for(int j=i+1;j<45;j++){
    int k=low(a[i]),h=low(a[j]);U x=a[i]|a[j];
    if((mode==1||mode>=4)&&!b.legal(x))continue;
    int f=b.plan.freq[k]+b.plan.freq[h];
    int cost=mode==1?f:mode==2?-past.count[k][h]:mode==3?past.count[k][h]:mode==4?usage[k]+usage[h]:8*f+usage[k]+usage[h]-past.count[k][h];
    v.emplace_back(cost,x);
 }
 stable_sort(v.begin(),v.end(),[](auto x,auto y){return x.first<y.first;});
 int i=0;U busy=0;
 for(auto [cost,x]:v)if(!(busy&x)){
    pairs[i++]=x;busy|=x;if(i==5)break;
 }
 assert(i==5);return pairs;
}
U ticket(Rng& rng,const Five& pairs,const array<U,45>& perm){
 U x=pairs[rng.roll(5)];
 while(bits(x)<6)x|=perm[rng.roll(45)];
 return x;
}
U guide(Rng& rng,U pair,const Game& base,Bag& b){
 int skip=rng.roll(10);U ban[45]{};
 for(int k=0;k<45;k++)ban[k]=b.forbid[k]|(1ULL<<k);
 for(int k=0;k<10;k++)if(k!=skip)for(U q=base.g[k];q;q&=q-1)ban[low(q)]|=base.g[k];
 U rest=FULL;for(U q=pair;q;q&=q-1)rest&=~ban[low(q)];
 if(ban[low(pair)]&(pair&(pair-1)))return 0;
 U x=pair;
 while(bits(x)<6&&rest){
   int n=rng.roll(bits(rest));U q=rest;while(n--)q&=q-1;
   x|=q&-q;rest&=~ban[low(q)];
 }
 return bits(x)==6?x:0;
}
int main(int argc,char**argv){
 string seed=argv[1];auto root=filesystem::path(argv[2]).parent_path().parent_path().parent_path();
 ifstream core(root/"state"/(seed+".replay.core"),ios::binary),refs(root/"state"/(seed+".bin"),ios::binary);
 ifstream extra("../1105-1254-lab1-hz-20261218/runs/B/"+seed+".bin",ios::binary);
 ofstream info(string(argv[2])+".pairs",ios::binary);
 assert(core&&refs&&extra&&info);History hist;
 return makeBank(argc,argv,[&](int code,Builder& b,Choices& opt){
    int mix=code/100000,mode=code/10000%10,n=code%10000;
    Produce p(b,opt);auto& bag=p.b;auto& rng=bag.rng;Set4 r;int k,len;U before,after;
    auto take=[&](auto& x){assert(core.read((char*)&x,sizeof(x)));};
    take(r);take(before);take(after);take(k);take(len);
    assert(k>0&&k<3000&&len>0&&len<1000&&r[0].g==p.r[0].g);
    for(int i=0;i<len;i++){Game g;take(g);opt.add(g);}
    for(int i=0;i<k;i++){U x;take(x);bag.put(x);}
    assert(bag.cards.size()==k);
    array<Game,9> saved;assert(refs.read((char*)&saved,sizeof(saved)));
    assert(saved[0].g==p.r[0].g);
    hist.next(bag.d.round);rng.s=before;auto perm=rng.perm();
    Rng uniform=rng;unordered_set<U> keys;
    auto original=choose(0,perm,hist,bag);
    while(keys.size()<840){U x=ticket(uniform,original,perm);if(!seen.present(x))keys.insert(x);}
    auto pairs=choose(mode,perm,hist,bag);
    // Anchor the five disjoint pairs in B, then sample locally improved sets containing them.
    vector<pair<int,U>> pool;int rank[45]{};
    for(int i=0;i<45;i++)rank[low(perm[i])]=i;
    for(U card:saved[8].g)for(U x=card;x;x&=x-1)for(U y=x&(x-1);y;y&=y-1){
      int a=low(x),b=low(y);int cost=mode==1?bag.plan.freq[a]+bag.plan.freq[b]:mode==2?-hist.count[a][b]:hist.count[a][b];
      pool.emplace_back(cost*10000+rank[a]*45+rank[b],(x&-x)|(y&-y));
    }
    sort(pool.begin(),pool.end());U busy=0;int at=0;
    for(auto [cost,x]:pool)if(!(busy&x)){
      busy|=x;pairs[at++]=x;if(at==5)break;
    }
    assert(at==5);
    if(mix){
      Basis record;array<Game,96> opts;
      assert(extra.read((char*)&record,sizeof(record))&&record.count==L&&extra.read((char*)&opts,sizeof(opts)));
      auto insert=[&](const Game& g){for(U x:g.g)bag.put(x);opt.add(g);};
      for(int j:{7,8})insert(saved[j]);
      for(int j=0;j<96;j++){if(j&&opts[j].v.a==opts[0].v.a)break;insert(opts[j]);}
    }
    bag.reserved=bag.cards.size();int directed=0;
    vector<U> primary;
    Env env(p.pred);
    auto matchedPair=[&](U x){for(U m:pairs)if((x&m)==m)return true;return false;};
    int paths=n/210;
    for(int j=0;j<paths;j++){
      int modes[]={5,0,4,3,1,7,2,6};
      State st(saved[8],env);vector<Ten> proposals;
      st.walk(rng,1350,modes[j%8],saved[8].v,j%2?900:340,proposals,j%3==0);
      for(auto& g:proposals){
        bool exists=false;
        for(U x:g)if(matchedPair(x)&&!seen.present(x))exists=true;
        if(!exists)continue;
        p.todo.push_back(g);
        for(U x:g)if(matchedPair(x)){
           if(!seen.present(x))primary.push_back(x);
           bag.put(x);
        }
      }
    }
    directed=primary.size();assert(directed<=n);
    for(int i=0;bag.cards.size()<bag.reserved+n;i++){
      assert(i<20000);
      U x=0;
      if(mix>=2&&i%4==0){
        x=guide(rng,pairs[rng.roll(5)],saved[7+rng.roll(2)],bag);
        if(x&&!seen.present(x))directed++;
      }
      if(!x)x=ticket(rng,pairs,perm);
      bag.put(x);
    }
    install(p);
    rng=uniform;bag.fill(-1);
    if(!mode&&!mix&&n==840)assert(rng.s==after);
    rng.s=after;
    int matched=0;for(U x:bag.cards)for(U y:pairs)if((x&y)==y){matched++;break;}
    emit(info,pairs);emit(info,matched);emit(info,directed);

    compareNow(p,r,true,4);
    if(mix){
      opt.scan(saved[7],4);opt.scan(saved[8],4);
      join(bag,opt,saved[7],saved[8]);join(bag,opt,saved[8],saved[7]);
    }
    unordered_set<U> used;
    for(auto& g:opt.candidates)for(U x:g.g)used.insert(x);
    vector<U> from;
    for(int i=0;i<n;i++)if(used.count(bag.cards[bag.reserved+i]))from.push_back(bag.cards[bag.reserved+i]);
    emit(info,int(from.size()));for(auto x:from)emit(info,x);
 });
}
