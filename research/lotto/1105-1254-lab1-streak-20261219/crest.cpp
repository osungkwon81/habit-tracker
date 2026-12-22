#include "engine.hpp"
using Series=array<Game,WIDTH>;
struct Borders{
    Work& w;
    Env env;
    vector<Game> choices;
    Borders(Work& v,const Preview& p):w(v),env(p){
      for(int j:{4,2,3,1})choices.push_back(w.ref[j]);
    }
    long long rank(Game x,int mode)const{
       int a=x.v.a-w.ref[4].v.a,b=x.v.j-w.ref[4].v.j;
       switch(mode){
         case 0:return 100*min(0,min(a,b))+a+5*b;
         case 1:return 80*min(0,b)+4*a+b;
         case 2:return 80*min(0,a)+a+4*b;
         case 3:return 30*min(0,b+2400)+6*a+b;
         case 4:return 30*min(0,b+6100)+6*a+b;
         case 5:return 30*min(0,b+12200)+6*a+b;
         case 6:return 30*min(0,b+24500)+6*a+b;
         default:return a+9*b;
       }
    }
    Game top(int mode){
       Game best=choices[0];long long v=rank(best,mode);
       for(auto& g:choices){long long u=rank(g,mode);if(u>v){best=g;v=u;}}
       return best;
    }
    void refine(int r,int mode){
      auto& rng=w.rng;auto focus=top(mode);
      auto parent=r==1?choices[1+rng.roll(3)]:r==3?top(rng.roll(8)):focus;
      int kinds[]={4,3,5,2,7,6,6,1};
      int temp[]={440,3900,1300,5400,750,240};
      vector<Ten> forms;
      State state(parent,env);
      int k=kinds[mode];Score bound=w.ref[4].v;
      if(mode>=3&&mode<=6)bound.j-=array<int,4>{2400,6100,12200,24500}[mode-3];
      if(mode==7)bound.a-=24000;
      state.walk(rng,5900,k,bound,temp[r]/2,forms,true);
      state.walk(rng,13500,k,bound,temp[r],forms,false);
      state.walk(rng,5300,mode==0?5:mode==7?1:0,bound,220,forms,true);
      for(auto& t:forms){
         auto next=w.exact(t);
         choices.push_back(next);
      }
    }
};
int main(int argc,char**argv){
 auto work=filesystem::path(argv[2]).parent_path();
 ifstream prior(work/"forge"/(string(argv[1])+".bin"),ios::binary);
 assert(prior);
 return generate(argc,argv,WIDTH,0xA16CD4AE99DD1173ULL,[&](Work& w){
   Preview p(w.bag);Borders search(w,p);
   Basis info;Series first;
   assert(prior.read((char*)&info,sizeof(info))&&prior.read((char*)&first,sizeof(first)));
   assert(info.count==L);
   for(auto& g:first){
     for(U x:g.g)assert(w.bag.legal(x));
     search.choices.push_back(g);
   }
   for(int r=0;r<6;r++){
     for(int mode=0;mode<8;mode++)search.refine(r,mode);
     for(int mode=0;mode<8;mode++)w.append(search.top(mode));
   }
 });
}
