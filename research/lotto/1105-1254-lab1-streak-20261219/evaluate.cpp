#include "engine.hpp"
struct Choice{int first,then,gate;};
struct Past{
 int grade=0,run=0,dry=0;bool fixed=false;
 bool use(int gate,U seed)const{
    switch(gate){
      case 0:return false;
      case 1:return grade>0;
      case 2:return grade==1;
      case 3:return grade>1;
      case 4:return run>=2;
      case 5:return dry>=2;
      case 6:return (run||dry)&&!fixed;
      case 7:return grade&&!fixed;
      default:{Rng q{seed^0x9DB44188B073CE05ULL};return q.roll(1000)<225;}
    }
 }
 void advance(int value,bool sponsor){
    grade=value;fixed=sponsor;
    run=value?run+1:0;dry=value?0:dry+1;
 }
};
int rankHit(U card,U winner,U bonus){
 int n=bits(card&winner);
 return n<3?0:n==3?1:n==4?2:n==5?3+bool(card&bonus):5;
}
using Cards=array<Game,244>;
template<class T>void take(istream& f,T& x){assert(f.read((char*)&x,sizeof(x)));}
#ifndef REPLAY_ONLY
int main(int argc,char**argv){
 assert(argc==3);
 ifstream index("cases/policies.txt"),truth("state/train",ios::binary),seed("state/sourceSeeds",ios::binary),anchor("state/anchors",ios::binary);
 Choice x;vector<Choice> policies;
 while(index>>x.first>>x.then>>x.gate)policies.push_back(x);
 int K=policies.size(),m=stoi(argv[1]);assert(K==stoi(argv[2])&&K>0&&m>0);
 array<array<U,2>,100> draws;take(truth,draws);assert(truth.peek()==EOF);
 for(string f:{"actions","grades","signatures","rates"})assert(!filesystem::exists("rounds/"+f));
 ofstream actions("rounds/actions",ios::binary),grades("rounds/grades",ios::binary),signatures("rounds/signatures",ios::binary),rates("rounds/rates",ios::binary);
 for(int k=2101;k<=2171;k++){
    string base=to_string(k);
    ifstream ix("cases/"+base+".ix",ios::binary),bank("work/united/"+base+".bin",ios::binary);
    vector<Past> log(K);vector<unsigned char> use(m),mask(K),id(K),hit(K);
    vector<array<long long,2>> total(K);
    for(int j=0;j<100;j++){
        U salt;array<U,20> fixed;take(seed,salt);take(anchor,fixed);
        assert(salt==((0x4449524543543235ULL+U(k)*0x1D2BA63ULL)^(U(j+1105)*1000003ULL)));
        Basis data;Cards pool;take(bank,data);take(bank,pool);assert(data.count==12000);
        assert(ix.read((char*)use.data(),m));
        int token[244];fill_n(token,244,-1);
        map<Ten,int> catalog;
        for(auto spot:use){
            Ten key=sortKey(pool[spot].g);
            token[spot]=catalog.emplace(key,catalog.size()).first->second;
        }
        for(int h=0;h<K;h++){
           auto& p=policies[h];int chosen=log[h].use(p.gate,salt)?p.then:p.first;
           int col=mask[h]=use[chosen];auto& g=pool[col];id[h]=token[col];
           total[h][0]+=g.v.a;total[h][1]+=g.v.j;
        }
        auto [win,bonus]=draws[j];bool sponsor=false;
        for(U card:fixed)if(bits(card&win)>=3)sponsor=true;
        int level[244]{};
        for(auto col:use)for(U t:pool[col].g)level[col]=max(level[col],rankHit(t,win,bonus));
        for(int h=0;h<K;h++){hit[h]=level[mask[h]];log[h].advance(hit[h],sponsor);}
        actions.write((char*)mask.data(),K);grades.write((char*)hit.data(),K);signatures.write((char*)id.data(),K);
    }
    seed.seekg(50*sizeof(U),ios::cur);anchor.seekg(50*sizeof(U)*20,ios::cur);
    rates.write((char*)total.data(),sizeof(total[0])*K);
 }
 for(auto s:{&actions,&grades,&signatures,&rates}){s->close();assert(*s);}
}
#endif
