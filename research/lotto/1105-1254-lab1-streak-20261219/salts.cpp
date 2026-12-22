#include "engine.hpp"
U altSalt;
string prefix;
#define generate(a,b,c,s,...) ::generate(a,b,c,(s)^altSalt,__VA_ARGS__)
#include "engine.hpp"
struct Arranger{
 Work& w;
 PairSearch fitter;
 int val[45]{};
 Arranger(Work& v):w(v),fitter{v.bag.plan,Rng{v.rng.next()}}{
   auto& p=fitter.pl;
   for(int i=0;i<45;i++){
     fitter.price[i]=3300*p.freq[i];
     for(int j=0;j<45;j++)for(int k=0;k<min(4,p.dual[i][j]);k++)fitter.adj[i][k]|=1ULL<<j;
   }
 }
 Ten fit(Ten form,int mode,int rounds){
    for(int i=0;i<45;i++)fitter.price[i]=3300*fitter.pl.freq[i]-w.past.feature(U(1)<<i,mode)*(mode==7?65:120);
    int best=INT32_MAX;Ten chosen{};
    for(int j=0;j<rounds||best==INT32_MAX;j++){
        assert(j<100);
        Graph g(fitter.assign(form));auto& rng=w.rng;
        for(int iter=0;iter<140;iter++){
            int a=rng.roll(45);
            if(iter%4){
              for(int h=0;h<45;h++){int i=(a+h)%45;if(g.adj[i]&fitter.adj[i][0]){a=i;break;}}
            }
            int lowcost=INT32_MAX,at=-1;
            int start=rng.roll(45);
            for(int h=0;h<45;h++){
               int i=(start+h)%45;
               if(i==a||!(g.deg[a]|g.deg[i]))continue;
               int d=fitter.diff(g,a,i);
               if(d<lowcost){lowcost=d;at=i;}
            }
            if(at<0||lowcost>9000||(lowcost>0&&rng.roll(5)))continue;
            g.apply(a,at);
            if(lowcost>0||iter<10)continue;
            int v=fitter.loss(g.g);
            if(v==INT32_MAX)continue;
            if(mode)for(U x:g.g)v-=w.past.feature(x,mode)*(mode>=5?70:120);
            if(v<best){best=v;chosen=g.g;}
        }
    }
    assert(linearArea(chosen)==linearArea(form));return chosen;
 }
};
int wheelMethod(int argc,char**argv){
 return generate(argc,argv,WIDTH,0x347190AC3E5D6D12ULL,[](Work& w){
    Arranger assign(w);
    for(int row=0;row<6;row++)for(int j=0;j<8;j++){
        Ten src=row==0?graph(w.rng,true):row==1?graph(w.rng,false):row==2?structure(18,w.rng):row==3?structure(22,w.rng):row==4?w.ref[4].g:w.ref[2].g;
        auto g=assign.fit(src,j,8);
        w.append(w.exact(g));
    }
 });
}

#include "engine.hpp"
struct SlotMove {
    Work& w;Env env;
    SlotMove(Work& work,const Preview& p):w(work),env(p){}
    Game proposal(int keep,int mode,int step){
        auto& rng=w.rng;auto& ref=w.ref[4];
        State st(ref,env);
        array<int,10> ord;iota(ord.begin(),ord.end(),0);rng.shuffle(ord);
        int affinity[45][45]{};
        if(mode==1||mode==2){
            U h=w.past.past[w.past.upto];
            stable_sort(ord.begin(),ord.end(),[&](int j,int k){return mode==1?bits(h&ref.g[j])<bits(h&ref.g[k]):bits(h&ref.g[j])>bits(h&ref.g[k]);});
        }
        int wa[]={10,20,10,9,40,14,10,10};
        int wj[]={32,10,26,48,6,30,30,30};
        int tilt[]={0,120,120,40,25,50,50,45};
        int width=10-keep;Ten optimal=ref.g;int best=INT32_MIN;bool moved=false;
        int a=0,j=0;
        auto feature=[&](U card){return w.past.feature(card,mode);};
        int value=0;
        for(int trial=0;trial<step;trial++){
            int slot=ord[rng.roll(width)];
            U old=st.g[slot];int n=State::sample(old,rng);U h=old^(1ULL<<n);
            st.attach(old,-1);
            U allowed=st.allowed(h)&~old;
            if(!allowed){st.attach(old,1);continue;}
            int m=State::sample(allowed,rng);
            U next=h|(1ULL<<m);
            Score x=st.estimate(h,n),y=st.estimate(h,m);
            int da=y.a-x.a,dj=y.j-x.j;
            int v=wa[mode]*da+wj[mode]*dj+tilt[mode]*10*(feature(next)-feature(old));
            if(mode==0||mode==3){
                int oldDef=min(a,0)+min(j,0),newDef=min(a+da,0)+min(j+dj,0);
                v+=(mode==0?15:8)*(newDef-oldDef);
            }
            double u=1.-double(trial)/step;
            if(v>=0||rng.roll(1000000)<1e6*exp(v/(1000+115000*u*u))){
                st.g[slot]=next;value+=v;a+=da;j+=dj;
                if(value>best&&st.g!=ref.g){best=value;optimal=st.g;moved=true;}
            }
            st.attach(st.g[slot],1);
        }
        if(!moved)return ref;
        auto answer=w.exact(optimal);
        assert(retain(answer.g,ref.g)>=keep);
        return answer;
    }
};
int repairMethod(int argc,char**argv){
 return generate(argc,argv,WIDTH,0x5612FD51A6A9B20DULL,[](Work& w){
    Preview p(w.bag);SlotMove search(w,p);
    for(int keep:{9,8,7,5,3,0})for(int mode=0;mode<8;mode++){
       Game a=search.proposal(keep,mode,(10-keep)*430+480);
       w.append(a);
    }
 });
}

#include "engine.hpp"
struct Furnace{
 Work& w;
 Env env;
 vector<Game> available;
 Furnace(Work& e,const Preview& p):w(e),env(p){
    for(int j:{4,2,3,1})available.push_back(w.ref[j]);
 }
 long long merit(const Game& g,int mode){
    const auto& target=w.ref[4].v;
    int a=g.v.a-target.a,b=g.v.j-target.j;
    switch(mode){
        case 0:return a+3*b;
        case 1:return 2*a+b;
        case 2:return a+7*b;
        case 3:return a+b+8*min(0,b);
        case 4:return b+a+8*min(0,a);
        case 5:return min(a,b)*7+a+3*b;
        case 6:return a+2*b;
        default:return 5*a+b;
    }
 }
 Game burn(int level,int mode){
    auto& rng=w.rng;int types[]={0,6,1,3,5,4,7,2};
    int chosen=level<2?0:level==2?(1+mode%3):0;
    if(level>=3){
       for(int j=0;j<available.size();j++){
          if(merit(available[j],mode)>merit(available[chosen],mode))chosen=j;
       }
    }
    auto source=available[chosen];State st(source,env);
    vector<Ten> moves;
    if(level!=1)st.walk(rng,3000+350*level,types[mode],w.ref[4].v,180+200*level,moves,true);
    int temp[]={350,2700,900,5200,410,1100};
    st.walk(rng,6400+1150*level,types[mode],w.ref[4].v,temp[level],moves,false);
    if(level>2)st.walk(rng,2300,types[mode],w.ref[4].v,120,moves,true);
    Game best=source;bool any=false;
    for(auto& next:moves)if(sortKey(next)!=sortKey(source.g)){
       auto g=w.exact(next);
       if(!any||merit(g,mode)>merit(best,mode)){best=g;any=true;}
    }
    available.push_back(best);return best;
 }
};
int forgeMethod(int argc,char**argv){
 return generate(argc,argv,WIDTH,0x1EA9D369AC889AA2ULL,[](Work& w){
    Preview p(w.bag);Furnace lab(w,p);
    for(int step=0;step<6;step++)for(int mode=0;mode<8;mode++)w.append(lab.burn(step,mode));
 });
}

#include "engine.hpp"
struct Staircase {
    Work& w;
    Ten cache[16]{};
    Staircase(Work& v):w(v){}
    void make(int e,int dir){
        Search x{w.bag.plan,Rng{w.rng.next()}};
        x.bound=0;x.edge=e;
        for(int i=0;i<45;i++)x.multiplier[i]=3300*w.bag.plan.freq[i];
        auto profile=x.profile();
        for(int h=0;h<10||x.best.a==0;h++){
            assert(h<=80);
            Ten st;
            if(e==15&&dir==0)st=graph(w.rng,true);
            else if(dir==1&&h%3==0)st=structure(e,w.rng);
            else if(dir==2&&h%3==0&&cache[e-15][0])st=cache[e-15];
            else st=x.propose(profile);
            x.improve(x.rename(st),750,dir==0);
        }
        auto g=x.best.t;assert(edges(g)==e&&x.best.a==linearArea(g));
        auto best=w.exact(g);
        if(dir==0)cache[e-15]=g;
        w.bag.plan.reset();
        for(U c:w.bag.cards)assert(seen.add(c));
        w.append(best);
    }
};
int stepsMethod(int argc,char**argv){
 return generate(argc,argv,48,0x9AE6173C814BB29AULL,[](Work& w){
    Staircase sweep(w);
    for(int i=15;i<=30;i++)for(int j:{0,1,2})sweep.make(i,j);
 });
}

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
int crestMethod(int argc,char**argv){
 auto work=filesystem::path(argv[2]).parent_path();
 ifstream prior(work/(prefix+"forge")/(string(argv[1])+".bin"),ios::binary);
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

int unitedMethod(int argc,char**argv){
 auto work=filesystem::path(argv[2]).parent_path();
 vector<ifstream> banks;
 for(string tag:{"wheel","repair","forge","steps","crest"}){
    banks.emplace_back(work/(prefix+tag)/(string(argv[1])+".bin"),ios::binary);assert(banks.back());
 }
 return generate(argc,argv,244,0xCD80E3698F55D103ULL,[&](Work& w){
    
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


#undef generate
int main(int argc,char**argv){
  assert(argc==5);prefix=argv[3];altSalt=stoull(argv[4],nullptr,16);
  auto tag=filesystem::path(argv[2]).filename().string().substr(prefix.size());
  if(tag=="wheel")return wheelMethod(3,argv);
  if(tag=="repair")return repairMethod(3,argv);
  if(tag=="forge")return forgeMethod(3,argv);
  if(tag=="steps")return stepsMethod(3,argv);
  if(tag=="crest")return crestMethod(3,argv);
  if(tag=="united")return unitedMethod(3,argv);
  return 1;
}
