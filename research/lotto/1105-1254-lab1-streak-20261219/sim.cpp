#define REPLAY_ONLY
#include "evaluate.cpp"
struct Stats {
 unsigned char pairs,triple,high,ascend,best,hit,solo,joint,third;
};
struct StateInput{
 U salt;array<U,20> fixed;
};
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 assert(argc==3);int k=stoi(argv[1]),trials=stoi(argv[2]);
 vector<int> gate(k);for(auto& g:gate)take(cin,g);
 array<StateInput,150> env;take(cin,env);
 using Pair=array<Ten,2>;vector<Pair> menus(150*k);
 assert(cin.read((char*)menus.data(),menus.size()*sizeof(Pair))&&cin.peek()==EOF);
 vector<Past> states(k);vector<Stats> out(k);
 for(int trial=0;trial<trials;trial++){
    Rng rng{0xD18A27610346DE91ULL^(U(trial+1)*0x168de22ca451e7bdULL)};
    fill(states.begin(),states.end(),Past{});fill(out.begin(),out.end(),Stats{});
    for(int j=0;j<150;j++){
       U win=rng.draw();U bonus;
       do{bonus=1ULL<<rng.roll(45);}while(win&bonus);
       auto& e=env[j];bool fixed=false;
       for(U f:e.fixed)if(bits(f&win)>=3){fixed=true;break;}
       for(int t=0;t<k;t++){
          auto& s=states[t];auto& z=out[t];
          auto& g=menus[j*k+t][s.use(gate[t],e.salt)];
          int level=0;
          for(U card:g)level=max(level,rankHit(card,win,bonus));
          z.pairs+=s.grade&&level;z.triple+=s.run>=2&&level;
          z.high+=level>1;z.ascend+=s.grade&&level>s.grade;
          z.third+=level>=3;z.hit+=level>0;z.solo+=level&&!fixed;z.joint+=level||fixed;
          s.advance(level,fixed);
          z.best=max(z.best,(unsigned char)s.run);
       }
    }
    cout.write((char*)out.data(),out.size()*sizeof(Stats));
 }
 cout.flush();assert(cout);
}
