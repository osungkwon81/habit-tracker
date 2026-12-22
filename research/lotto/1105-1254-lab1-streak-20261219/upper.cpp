#include "../1105-1254-lab1-coverage-20261217/common.hpp"
#include <unordered_map>
void subs(U card,int take,U prefix,vector<U>& output){
 if(!take){output.push_back(prefix);return;}
 for(U x=card;x;x&=x-1)subs(x&(x-1),take-1,prefix|(x&-x),output);
}
void place(U free,int need,U core,int mask,unordered_map<U,int>& cache){
 if(!need){cache[core]|=mask;return;}
 for(;free;free&=free-1)place(free&(free-1),need-1,core|(free&-free),mask,cache);
}
int area(const Ten& g,int threshold){
 unordered_map<U,int> cache;vector<U> part[10];
 for(int i=0;i<10;i++){
    assert(bits(g[i])==6);
    for(int j=0;j<i;j++){
      int n=bits(g[i]&g[j]);assert(n<6);
      if(n<2*threshold-6)continue;
      for(int q:{i,j})if(part[q].empty())subs(g[q],threshold,0,part[q]);
      int mask=(1<<i)|(1<<j);
      for(U a:part[i])for(U b:part[j]){
         int k=bits(a|b);if(k<=6)place(FULL^(a|b),6-k,a|b,mask,cache);
      }
    }
 }
 int den=10*(threshold==4?11350:235);
 for(auto [_,m]:cache)den-=bits(m)-1;
 return den;
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);Ten x;
 while(cin.read((char*)&x,sizeof(x))){
    int v[2]={area(x,4),area(x,5)};
    cout.write((char*)v,sizeof(v));
 }
 assert(cin.eof()&&!cin.gcount());cout.flush();assert(cout);
}
