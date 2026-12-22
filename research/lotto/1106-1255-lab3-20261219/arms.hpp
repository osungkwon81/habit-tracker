#pragma once
#include "geometry.hpp"
#include <deque>
#include <functional>
struct Draw { U win=0, bonus=0; };
vector<Draw> draws(1);
void readHistory(){
 ifstream f("draws.tsv");
 int t,x;
 while(f>>t){
    assert(t==draws.size());U win=0;
    for(int i=0;i<6;i++){f>>x;assert(x>=1&&x<=45);win|=1ULL<<(x-1);}
    f>>x;assert(x>=1&&x<=45);U b=1ULL<<(x-1);assert(bits(win)==6&&!(win&b));
    draws.push_back({win,b});
 }
 assert(draws.size()==1256);
}
struct Profile {
 int t,w;
 int n[45]{},shorter[45]{},lag[45]{},pair[45][45]{};
 int triples[14190]{};
 vector<int> follow;
 int rank3(int i,int j,int k) const {return i+C[j][2]+C[k][3];}
 Profile(int target,int window):t(target),w(window){
   assert(t>w+1);fill(lag,lag+45,w+1);
   vector<std::pair<int,int>> prev;
   for(int j=1;j<=w;j++){
     auto g=draws[t-j].win;
     for(U a=g;a;a&=a-1){
       int x=low(a);n[x]++;shorter[x]+=(j<=w/4);lag[x]=min(lag[x],j);
       for(U b=a&(a-1);b;b&=b-1){
         int y=low(b);pair[x][y]++;pair[y][x]++;
         for(U c=b&(b-1);c;c&=c-1)triples[rank3(x,y,low(c))]++;
       }
     }
     if(j>1){
       int u=bits(g&draws[t-1].win),v=bits(draws[t-j-1].win&draws[t-2].win);
       prev.emplace_back(-10*u-v,j);
     }
   }
   sort(prev.begin(),prev.end());
   for(auto [score,j]:prev)follow.push_back(t-j+1);
   assert(*max_element(follow.begin(),follow.end())<t);
 }
 int trend(int i,int mode)const{
   switch(mode){
     case 0:return n[i];case 1:return -n[i];
     case 2:return 4*shorter[i]-n[i];case 3:return n[i]-4*shorter[i];
     case 4:return lag[i];case 5:return -lag[i];
     case 6:return -abs(lag[i]-7);default:return abs(lag[i]-7);
   }
 }
 int repeat3(U g)const{
   int hit=0;
   for(U a=g;a;a&=a-1)for(U b=a&(a-1);b;b&=b-1)for(U c=b&(b-1);c;c&=c-1)
      hit+=triples[rank3(low(a),low(b),low(c))];
   return hit;
 }
};
constexpr int windows[]={24,52,104,312};
struct Past{
 int t;
 Profile a,b,c,d;
 explicit Past(int round):t(round),a(round,24),b(round,52),c(round,104),d(round,312){}
 const Profile& at(int k) const{ return k==0?a:k==1?b:k==2?c:d; }
};
U pull(U source,int count,Rng& r){
 assert(bits(source)>=count);
 U g=0;
 for(int i=0;i<count;i++){U x=sampleOne(source,r);source^=x;g|=x;}
 return g;
}
template<typename F> Ten unique10(F fn,Rng& r){
 Ten g{};int j=0;
 for(int i=0;i<10;i++){
   do {g[i]=(++j>180)?r.draw():fn(i);} while(find(g.begin(),g.begin()+i,g[i])!=g.begin()+i);
 }
 assert(valid(g));return g;
}
using Map45=array<U,45>;
Map45 order45(const Profile& h,int mode,Rng& r){
 auto p=r.perm();
 if(mode>=0)stable_sort(p.begin(),p.end(),[&](U x,U y){return h.trend(low(x),mode)>h.trend(low(y),mode);});
 return p;
}
int extreme(U x,int mode){
 int sum=0,ends[10]{},odd=0,rep=0,first=low(x),last=0;
 for(U m=x;m;m&=m-1){int i=low(m)+1;sum+=i;rep+=ends[i%10]++;odd+=i%2;last=i;}
 int runs=bits(x&(x>>1));
 switch(mode){case 0:return abs(sum-138);case 1:return runs;case 2:return rep;case 3:return abs(odd-3);
 case 4:return first-last;case 5:return last-first;case 6:return -abs(sum-138)-runs*8-rep*5;default:return sum>138?sum:-sum+276;}
}
int rankcase(int fam,int k){return 100*fam+k;}
Ten directCase(const Past& x,int family,int k,U seed){
 const Profile& h=x.at(k%4);
 Rng r{seed^(0xA24BAED4963EE407ULL*U(family+1))};
 int style=k/4;
 U last=draws[x.t-1].win;
 if(family==1){return permuteAll(direct(k),r.perm());}
 if(family==2||family==3){
    // Frequency and reversal. Allow concentration and unrestricted overlaps.
    int modes[]={0,1,2,3,4,5,6,7};
    int ballot=family==2?2:5;
    return unique10([&](int i){
       U g=0;
       for(int j=0;j<6;j++){
         int best=-9999;U pick=0;
         for(int a=0;a<ballot;a++){
           U y=sampleOne(FULL^g,r);int v=h.trend(low(y),modes[style]);
           if(v>best)pick=y,best=v;
         }
         g|=pick;
       }
       return g;
    },r);
 }
 if(family==4){
   return unique10([&](int i){
      U g=1ULL<<r.roll(45);
      for(int j=1;j<6;j++){
         int best=-99999;U pick=0;
         for(int n=0;n<3+4*(style/2);n++){
            U y=sampleOne(FULL^g,r);int v=0;
            for(U a=g;a;a&=a-1)v+=h.pair[low(a)][low(y)];
            if(style%2)v=-v;
            if(v>best)best=v,pick=y;
         }
         g|=pick;
      }return g;
   },r);
 }
 if(family==5){
   int n=style%4+1;
   return unique10([&](int i){
     U original=draws[x.t-1-r.roll(h.w)].win;
     if(style==4)n=5;
     if(style==5)n=1+r.roll(5);
     return pull(original,n,r)|pull(FULL^original,6-n,r);
   },r);
 }
 if(family==6){
   return unique10([&](int i){
     int span=style>=3?min(20,int(h.follow.size())):min(7,int(h.follow.size()));
     U near=draws[h.follow[r.roll(span)]].win; int n=1+2*(style%3);
     return pull(near,n,r)|pull(FULL^near,6-n,r);
   },r);
 }
 if(family==7){
   int sizes[]={10,16,22,28,34,40};
   auto p=order45(h,k%4==0?-1:k%4==1?0:k%4==2?1:2,r);
   U allowed=0;
   for(int i=0;i<sizes[style];i++)allowed|=p[i];
   return unique10([&](int i){return pull(allowed,6,r);},r);
 }
 if(family==8){
    auto p=order45(h,k%4==0?-1:k%4==1?0:k%4==2?1:2,r);
    int n=min(style+1,5);U core=accumulate(p.begin(),p.begin()+n,U(0));
    return unique10([&](int i){
      if(style==5&&i%2)return r.draw();
      return core|pull(FULL^core,6-n,r);
    },r);
 }
 if(family==9){
    return unique10([&](int i){
      U best=0;int hi=-9999;
      for(int j=0;j<(4<<(k%4));j++){
        U g=r.draw();int val=extreme(g,style);
        if(val>hi)hi=val,best=g;
      }return best;
    },r);
 }
 if(family==10){
    return unique10([&](int i){
       int n=style<4?style:style==4?i%4:2*(i%3);
       U old=k%4==0?last:k%4==1?draws[x.t-2].win:k%4==2?draws[x.t-1-r.roll(8)].win:draws[x.t-1-r.roll(52)].win;
       return pull(old,n,r)|pull(FULL^old,6-n,r);
    },r);
 }
 if(family==11){
   return unique10([&](int i){
      U best=0;int hi=-9999;
      for(int j=0;j<(3<<(style/2));j++){
         U g=r.draw();int val=h.repeat3(g)*(style%2?-1:1);
         if(val>hi)hi=val,best=g;
      }return best;
   },r);
 }
 if(family==12||family==13){
    int m[]={0,1,2,3,6,7};auto p=order45(h,m[style],r);
    int layout=family==12?0:1;
    auto g=direct(layout);
    // Shuffle within the repeated 15 and the single-use 30 separately.
    for(int i=14;i>0;i--)swap(p[i],p[r.roll(i+1)]);
    for(int i=44;i>15;i--)swap(p[i],p[15+r.roll(i-14)]);
    return permuteAll(g,p);
 }
 if(family==14){
    // Behavior of ten draws a fixed distance apart, circularly relabelled.
    int gaps[]={1,2,4,8,16,32};
    auto p=r.perm();int offset=r.roll(45),start=r.roll(16);
    return unique10([&](int i){
      U g=draws[x.t-1-start-i*gaps[style]].win;
      int d=k%4==0?0:k%4==1?offset:k%4==2?(offset+i*7)%45:0;
      if(k%4==3)return relabel(g,p);
      return ((g<<d)|(g>>(45-d)))&FULL;
    },r);
 }
 if(family==15){
    // Cover previously observed scenarios or avoid them. No reuse of t.
    vector<unsigned char> covered(h.w);Ten out{};
    for(int i=0;i<10;i++){
       int hi=-100000000;U best=0;
       for(int iter=0;iter<(5<<(style/2));iter++){
          U z=r.draw();if(find(out.begin(),out.begin()+i,z)!=out.begin()+i)continue;
          int merit=0;
          for(int j=0;j<h.w;j++){
             int m=bits(z&draws[x.t-1-j].win);
             if(m>=3)merit+=covered[j]?0:m>=4?8:2;
          }
          int v=(style%2?-1:1)*merit;if(v>hi)best=z,hi=v;
       }
       if(!best)do best=r.draw();while(find(out.begin(),out.begin()+i,best)!=out.begin()+i);
       out[i]=best;
       for(int j=0;j<h.w;j++)if(bits(best&draws[x.t-1-j].win)>=3)covered[j]=1;
    }
    return out;
 }
 if(family==16){
    // Direct improvement on ten games by swapping one number or one ticket.
    Ten g=independent(r);
    int turns=12<<(style%3),aim=k%4;
    auto value=[&](int d){return aim==0?cost[d]:aim==1?(d>=3?1:0):aim==2?d*d:d>=2?1:0;};
    for(int i=0;i<turns;i++){
       int slot=r.roll(10);U z=g[slot];
       U y=style>=3?r.draw():z^sampleOne(z,r)^sampleOne(FULL^z,r);
       int delta=0;
       for(int j=0;j<10;j++)if(j!=slot)delta+=value(bits(y&g[j]))-value(bits(z&g[j]));
       if(delta<0&&find(g.begin(),g.end(),y)==g.end())g[slot]=y;
    }
    return g;
 }
 abort();
}
