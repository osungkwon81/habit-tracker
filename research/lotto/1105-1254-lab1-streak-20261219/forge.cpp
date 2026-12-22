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
int main(int argc,char**argv){
 return generate(argc,argv,WIDTH,0x1EA9D369AC889AA2ULL,[](Work& w){
    Preview p(w.bag);Furnace lab(w,p);
    for(int step=0;step<6;step++)for(int mode=0;mode<8;mode++)w.append(lab.burn(step,mode));
 });
}
