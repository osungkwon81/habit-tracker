#include "arms.hpp"
struct Record {
 unsigned char a[5]{},balls=0,shared=0,maxPair=0,matched=0,best=0;
 int win() const{return best>=3;}
 int high() const{return best>=4;}
};
static_assert(sizeof(Record)==10);
Record evaluate(const Ten& g,const Draw& d){
    Record z;U used=0;
    for(int i=0;i<10;i++){
       U m=g[i];used|=m;
       int count=bits(m&d.win);
       z.matched+=count;z.best=max<int>(z.best,count);
       if(count>=3)z.a[count==6?4:count==5?2+int(bool(m&d.bonus)):count-3]++;
       for(int j=0;j<i;j++){
          int p=bits(m&g[j]);
          z.shared+=p;z.maxPair=max<int>(z.maxPair,p);
       }
    }
    z.balls=bits(used);return z;
}
const vector<int> arms={100,101,201,205,210,215,219,301,402,406,506,611,714,801,907,1005,1101,1105,1218,1304,1415,1509,1622};
using Archive=deque<vector<Record>>;
Ten strategy(const vector<Ten>& decks,const Archive& previous,int f,int k,U seed){
 const int w=4<<(k%4),goal=k/4;assert(previous.size()>=w);
 vector<pair<int,int>> scored;
 Rng r{seed^(0x4449424F58434153ULL*U(f))};
 for(int i=0;i<decks.size();i++){
    int value=0;
    for(int j=0;j<w;j++){
       auto z=previous[previous.size()-1-j][i];
       int points[]={z.win(),z.win()+6*z.high(),z.best==2,3*z.matched+int(z.best),2*z.win()+z.high(),z.win()-3*z.high()};
       int weight=goal==4&&j<w/4?4:1;
       value+=points[goal]*weight;
    }
    if(f==18)value=-value;
    scored.emplace_back(-(value*10000+r.roll(10000)),i);
 }
 sort(scored.begin(),scored.end());
 if(f<19)return decks[scored[0].second];
 Ten out{};
 for(int t=0;t<10;t++){
   int a=t<7?scored[0].second:scored[1].second;
   U best=0;int minPenalty=100000000;
   for(U z:decks[a]){
      int penalty=0;for(int j=0;j<t;j++)penalty+=cost[bits(out[j]&z)];
      if(penalty<minPenalty&&find(out.begin(),out.begin()+t,z)==out.begin()+t)best=z,minPenalty=penalty;
   }
   assert(best);out[t]=best;
 }
 return out;
}
Ten fetch(map<int,Ten>& cache,int code,const Past& profile,U seed,const vector<Ten>& decks,const Archive& previous,const Ten& base){
 if(cache.count(code))return cache.at(code);
 int f=code/100,k=code%100;
 if(code==0)return base;
 if(code==1){Rng random{seed^0x71c0f1ae921394d5ULL};return independent(random);}
 if(f>=17&&f<=19)return strategy(decks,previous,f,k,seed);
 assert(f>=1&&f<=16);
 return directCase(profile,f,k,seed);
}
int main(int argc,char**argv){
 tables();readHistory();string mode=argv[1];
 int first=stoi(argv[2]),last=stoi(argv[3]);
 int lo=stoi(argv[4]),hi=stoi(argv[5]);
 bool train=mode=="train";
 string folder=string("result/")+mode;
 vector<int> ids;
 if(train){
    ids={0,1};
    for(int f=1;f<=19;f++)for(int i=0;i<(f==1?6:24);i++)ids.push_back(rankcase(f,i));
    ofstream list(folder+".codes");for(int v:ids)list<<v<<'\n';
 }else{
    ifstream list(folder+".codes");int v;while(list>>v)ids.push_back(v);
 }
 assert(ids.size()>=3&&set<int>(ids.begin(),ids.end()).size()==ids.size());
 vector<Past> features;features.reserve(last-first+33);
 for(int t=first-32;t<=last;t++)features.emplace_back(t);
 for(int p=lo;p<=hi;p++){
    ifstream in("base/"+to_string(p)+".tsv");
    assert(in);
    string pre=folder+"/"+to_string(p);
    assert(!filesystem::exists(pre+".scores"));
    ofstream out(pre+".scores",ios::binary);
    ofstream games;if(!train)games.open(pre+".decks",ios::binary);
    Archive previous;
    for(auto& x:features){
       auto t=x.t;U seed=experimentSeed(p,t);
       map<int,Ten> cache;vector<Ten> decks;
       for(int id:arms){
          Ten v=directCase(x,id/100,id%100,seed);assert(valid(v));cache[id]=v;decks.push_back(v);
       }
       if(t>=first){
          int ti=0,pi=0;U si=0;Ten ref{};
          in>>ti>>pi>>si;for(U& m:ref)in>>m;
          assert(ti==t&&pi==p&&si==seed&&in&&valid(ref));
          vector<Ten> batch;
          for(int id:ids){
             Ten v=fetch(cache,id,x,seed,decks,previous,ref);assert(valid(v));batch.push_back(v);
          }
          for(auto& group:batch){
             auto stats=evaluate(group,draws[t]);emit(out,stats);if(!train)emit(games,group);
          }
       }
       vector<Record> log;for(auto& group:decks)log.push_back(evaluate(group,draws[t]));
       previous.push_back(std::move(log));
       if(previous.size()>32)previous.pop_front();
    }
    out.close();assert(out);if(!train){games.close();assert(games);}
    cout<<p<<' '<<ids.size()<<' '<<time(nullptr)<<endl;
 }
}
