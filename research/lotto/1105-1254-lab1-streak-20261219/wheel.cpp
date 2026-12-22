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
int main(int argc,char**argv){
 return generate(argc,argv,WIDTH,0x347190AC3E5D6D12ULL,[](Work& w){
    Arranger assign(w);
    for(int row=0;row<6;row++)for(int j=0;j<8;j++){
        Ten src=row==0?graph(w.rng,true):row==1?graph(w.rng,false):row==2?structure(18,w.rng):row==3?structure(22,w.rng):row==4?w.ref[4].g:w.ref[2].g;
        auto g=assign.fit(src,j,8);
        w.append(w.exact(g));
    }
 });
}
