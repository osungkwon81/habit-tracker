#pragma once
#include "../1105-1254-lab1-coverage-20261217/exact.hpp"
#include <map>
#include <set>
#include <ctime>
#include <iomanip>
#include <random>
#include <stdexcept>
using Edge=pair<int,int>;
bool valid(const Ten& g){
 for(int i=0;i<10;i++){
    if(bits(g[i])!=6 || (g[i]&~FULL))return false;
    for(int j=0;j<i;j++)if(g[i]==g[j])return false;
 }
 return true;
}
Ten independent(Rng& rng){
 Ten g{};
 for(int i=0;i<10;i++)do{g[i]=rng.draw();}while(find(g.begin(),g.begin()+i,g[i])!=g.begin()+i);
 return g;
}
Ten design(const vector<Edge>& es){
 Ten g{};int k=0;
 for(auto [a,b]:es){assert(a!=b);g[a]|=1ULL<<k;g[b]|=1ULL<<k++;}
 for(U& m:g)while(bits(m)<6){assert(k<45);m|=1ULL<<k++;}
 assert(valid(g));return g;
}
Ten direct(int mode){
 vector<Edge> edges;
 if(mode==0){
    for(int i=0;i<5;i++)for(int j=0;j<3;j++)edges.emplace_back(i,5+(i+j)%5);
 }else if(mode==1){
    for(int i=0;i<6;i++)for(int j=0;j<i;j++)edges.emplace_back(j,i);
 }else if(mode==2){
    for(int i=0;i<10;i++)edges.emplace_back(i,(i+1)%10);
    for(int i=0;i<5;i++)edges.emplace_back(i,i+5);
 }else if(mode==3){
    for(int i=0;i<5;i++)for(int j=0;j<i;j++)edges.emplace_back(j,i);
    for(int i=5;i<10;i++)edges.emplace_back(i,5+(i-4)%5);
 }else if(mode==4){
    for(int i=0;i<5;i++)for(int j=0;j<i;j++){
        edges.emplace_back(j,i);edges.emplace_back(j+5,i+5);
    }
 }else if(mode==5){
    for(int i=0;i<10;i++)for(int j=0;j<i;j++)if(i/4==j/4)edges.emplace_back(i,j);
    edges.emplace_back(0,8); edges.emplace_back(4,9);
 }else abort();
 return design(edges);
}
U sampleOne(U u,Rng& r){
 assert(u);int n=r.roll(bits(u));
 while(n--)u&=u-1;
 return u&-u;
}
struct Detail {int area,seen,pairSum,maxOverlap;
 explicit Detail(const Ten& g):area(single(g)),seen(0),pairSum(0),maxOverlap(0){
    U all=0;
    for(int i=0;i<10;i++){
      all|=g[i];
      for(int j=0;j<i;j++){int d=bits(g[i]&g[j]);pairSum+=d;maxOverlap=max(maxOverlap,d);}
    }
    seen=bits(all);
 }
};
inline void tenout(ostream& f,const Ten& g){for(U m:g)f<<'\t'<<m;}
inline U experimentSeed(int p,int t){return (0x4449524543543235ULL+U(p)*0x1D2BA63ULL)^(1000003ULL*t);}
inline Ten permuteAll(Ten a,const array<U,45>& p){for(auto& m:a)m=relabel(m,p);return a;}
